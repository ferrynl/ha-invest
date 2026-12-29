"""Run the app upgrade and rollback on a disposable Home Assistant OS VM."""
import json
import re
import shlex
import sys
import time
import uuid
from pathlib import Path

import pexpect

APP = "local_aandelen_dashboard"
CONTAINER = "app_" + APP
SUPERVISOR_DATA = "/mnt/data/supervisor"


def guest_command(vm, command, timeout=300):
    marker = uuid.uuid4().hex
    # Match a dedicated status line so the serial echo cannot end the command.
    vm.sendline(f"printf '\\n{marker}:begin\\n'; " + command + f"; printf '\\n{marker}:%s\\n' $?")
    vm.expect(fr"\r*\n{marker}:begin\r*\n", timeout=30)
    vm.expect(fr"\r*\n{marker}:(\d+)\r*\n", timeout=timeout)
    output = vm.before.strip()
    return int(vm.match.group(1)), output


def run(vm, command, timeout=300):
    status, output = guest_command(vm, command, timeout)
    if status:
        raise RuntimeError(f"Guest command failed ({status}): {command} | {output}")
    return output


def supervisor_data(vm, command):
    output = run(vm, command + " --raw-json")
    # Supervisor commands that wait for a job also print progress to the serial TTY.
    response = json.loads(output.splitlines()[-1])
    if response.get("result") != "ok":
        raise RuntimeError(f"Supervisor command failed: {command}")
    return response["data"]


def wait_until(vm, command, timeout=420):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if guest_command(vm, command, timeout=60)[0] == 0:
            return
        time.sleep(5)
    raise RuntimeError(f"Guest did not become ready: {command}")


def stage(vm, archive):
    source = f"{SUPERVISOR_DATA}/apps/local/home-invest"
    if guest_command(vm, f"test -d {SUPERVISOR_DATA}/apps/local")[0] != 0:
        source = f"{SUPERVISOR_DATA}/addons/local/home-invest"
    run(vm, f"rm -rf {source} && mkdir -p {source}"
        f" && tar -xzf /tmp/home-invest-tests/{archive} -C {source} --strip-components=1"
        f" && test -s {source}/config.yaml")
    run(vm, "ha store reload")


def in_app(vm, code):
    return run(vm, f"docker exec {CONTAINER} python -c {shlex.quote(code)}", timeout=60)


def check_app(vm, version, symbols):
    wait_until(vm, f"docker exec {CONTAINER} python -c "
               "\"from urllib.request import urlopen; "
               "assert urlopen('http://127.0.0.1:8099/', timeout=5).status == 200\"")
    in_app(vm, f"import sqlite3; from version import APP_VERSION; from storage import Store; "
           f"assert APP_VERSION == {version!r}, APP_VERSION; "
           f"s = Store('/data'); "
           f"assert [p['symbol'] for p in s.state()['purchases']] == {symbols!r}; "
           "db = sqlite3.connect(s.path.as_uri() + '?mode=ro', uri=True); "
           "assert db.execute('PRAGMA integrity_check').fetchone()[0] == 'ok'; db.close()")


def add_purchase(vm, symbol):
    data = dict(symbol=symbol, exchange="AMSTERDAM", currency="EUR",
                name=symbol, quantity=2, price=10, purchased_on="2025-04-07")
    in_app(vm, f"from storage import Store; Store('/data').add({data!r})")


def main(image, assets, version, revision):
    args = [
        "-machine", "pc", "-accel", "kvm", "-cpu", "host", "-smp", "2",
        "-m", "4096", "-bios", "/usr/share/ovmf/OVMF.fd",
        "-drive", f"file={image},format=qcow2,if=virtio",
        "-drive", f"file={assets},format=raw,if=virtio,readonly=on",
        "-nic", "user,model=virtio-net-pci", "-display", "none",
        "-serial", "stdio", "-monitor", "none",
    ]
    with pexpect.spawn("qemu-system-x86_64", args, encoding="utf-8",
                       codec_errors="replace", dimensions=(40, 200)) as vm:
        vm.logfile_read = sys.stdout
        vm.expect("homeassistant login:", timeout=300)
        vm.sendline("root")
        vm.expect(r"# ", timeout=90)
        wait_until(vm, "ha supervisor info >/dev/null 2>&1"
                   " && ha core info >/dev/null 2>&1")

        supervisor = supervisor_data(vm, "ha supervisor info")
        if supervisor.get("update_available"):
            guest_command(vm, "ha supervisor update", timeout=420)
        wait_until(vm, "ha store reload >/dev/null 2>&1")

        run(vm, "mkdir -p /tmp/home-invest-tests && mount -t ext4 -o ro /dev/vdb /tmp/home-invest-tests")
        stage(vm, "previous.tar.gz")
        run(vm, f"ha apps install {APP}", timeout=720)
        run(vm, f"ha apps start {APP}")
        check_app(vm, "0.70.49", [])
        add_purchase(vm, "HATEST.AS")
        check_app(vm, "0.70.49", ["HATEST.AS"])
        backup = supervisor_data(vm, f"ha backups new --name before-upgrade --app {APP}")
        slug = backup["slug"]
        if not re.fullmatch(r"[0-9a-f]{8}", slug):
            raise ValueError("Supervisor did not return a valid backup slug")

        candidate_image = f"127.0.0.1:5000/home-invest-acceptance-amd64:{version}"
        run(vm, "docker load -i /tmp/home-invest-tests/images.tar.gz", timeout=420)
        run(vm, "docker run -d --name acceptance-registry -p 127.0.0.1:5000:5000 registry:3.0.0")
        wait_until(vm, "docker exec acceptance-registry wget -q -O /dev/null http://127.0.0.1:5000/v2/")
        run(vm, f"docker push {candidate_image}", timeout=420)
        stage(vm, "candidate.tar.gz")
        run(vm, f"ha apps update {APP}", timeout=720)
        check_app(vm, version, ["HATEST.AS"])
        revision_query = '{{index .Config.Labels "org.opencontainers.image.revision"}}'
        running_revision = run(vm, f"docker inspect -f {shlex.quote(revision_query)} {CONTAINER}")
        if running_revision.strip() != revision:
            raise RuntimeError("Supervisor did not start the candidate checkout image")
        add_purchase(vm, "HATEST2.AS")

        stage(vm, "previous.tar.gz")
        run(vm, f"ha backups restore {slug} --homeassistant=false --app {APP}",
            timeout=720)
        wait_until(vm, f"docker inspect -f '{{{{.State.Running}}}}' {CONTAINER}"
                   f" 2>/dev/null | grep -qx true || ha apps start {APP}")
        check_app(vm, "0.70.49", ["HATEST.AS"])
        print("Supervisor installation, upgrade, backup restore and rollback passed.")


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), sys.argv[3], sys.argv[4])
