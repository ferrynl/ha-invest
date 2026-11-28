"""Run the app upgrade and rollback on a disposable Home Assistant OS VM."""
import functools
import http.server
import json
import re
import shlex
import sys
import threading
import time
import uuid
from pathlib import Path

import pexpect

APP = "local_aandelen_dashboard"
CONTAINER = "addon_" + APP
SOURCE = "/mnt/data/supervisor/addons/local/home-invest"


def guest_command(vm, command, timeout=300):
    marker = uuid.uuid4().hex
    # Match a dedicated status line so the serial echo cannot end the command.
    vm.sendline(f"printf '\\n{marker}:begin\\n'; " + command + f"; printf '\\n{marker}:%s\\n' $?")
    vm.expect(fr"\r?\n{marker}:begin\r?\n", timeout=30)
    vm.expect(fr"\r?\n{marker}:(\d+)\r?\n", timeout=timeout)
    output = vm.before.strip()
    return int(vm.match.group(1)), output


def run(vm, command, timeout=300):
    status, output = guest_command(vm, command, timeout)
    if status:
        raise RuntimeError(f"Guest command failed ({status}): {command} | {output}")
    return output


def wait_until(vm, command, timeout=420):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if guest_command(vm, command, timeout=60)[0] == 0:
            return
        time.sleep(5)
    raise RuntimeError(f"Guest did not become ready: {command}")


def stage(vm, port, archive):
    run(vm, f"wget -q -O /tmp/home-invest.tar.gz http://10.0.2.2:{port}/{archive}"
        f" && rm -rf {SOURCE} && mkdir -p {SOURCE}"
        f" && tar -xzf /tmp/home-invest.tar.gz -C {SOURCE} --strip-components=1")
    run(vm, "ha store reload")


def in_app(vm, code):
    return run(vm, f"docker exec {CONTAINER} python -c {shlex.quote(code)}", timeout=60)


def check_app(vm, version, symbols):
    wait_until(vm, f"docker exec {CONTAINER} python -c "
               "\"from urllib.request import urlopen; "
               "assert urlopen('http://127.0.0.1:8099/', timeout=5).status == 200\"")
    in_app(vm, f"from version import APP_VERSION; from storage import Store; "
           f"assert APP_VERSION == {version!r}, APP_VERSION; "
           f"s = Store('/data'); "
           f"assert [p['symbol'] for p in s.state()['purchases']] == {symbols!r}; "
           "assert s.connect().execute('PRAGMA integrity_check').fetchone()[0] == 'ok'")


def add_purchase(vm, symbol):
    data = dict(symbol=symbol, exchange="AMSTERDAM", currency="EUR",
                name=symbol, quantity=2, price=10, purchased_on="2025-04-07")
    in_app(vm, f"from storage import Store; Store('/data').add({data!r})")


def main(image, assets, version):
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=assets)
    with http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        port = server.server_port
        args = [
            "-machine", "pc", "-accel", "kvm", "-cpu", "host", "-smp", "2",
            "-m", "4096", "-bios", "/usr/share/ovmf/OVMF.fd",
            "-drive", f"file={image},format=qcow2,if=virtio",
            "-nic", "user,model=virtio-net-pci", "-display", "none",
            "-serial", "stdio", "-monitor", "none",
        ]
        try:
            with pexpect.spawn("qemu-system-x86_64", args, encoding="utf-8",
                               codec_errors="replace", dimensions=(40, 200)) as vm:
                vm.logfile_read = sys.stdout
                vm.expect("homeassistant login:", timeout=300)
                vm.sendline("root")
                vm.expect(r"# ", timeout=90)
                wait_until(vm, "ha supervisor info >/dev/null 2>&1"
                           " && ha core info >/dev/null 2>&1")

                stage(vm, port, "previous.tar.gz")
                run(vm, f"ha apps install {APP}", timeout=720)
                run(vm, f"ha apps start {APP}")
                check_app(vm, "0.70.49", [])
                add_purchase(vm, "HATEST.AS")
                check_app(vm, "0.70.49", ["HATEST.AS"])
                backup = run(vm, f"ha backups new --name before-upgrade --app {APP} --raw-json")
                slug = json.loads(backup)["data"]["slug"]
                if not re.fullmatch(r"[0-9a-f]{8}", slug):
                    raise ValueError("Supervisor did not return a valid backup slug")

                stage(vm, port, "candidate.tar.gz")
                run(vm, f"ha apps update {APP}", timeout=720)
                check_app(vm, version, ["HATEST.AS"])
                add_purchase(vm, "HATEST2.AS")

                stage(vm, port, "previous.tar.gz")
                run(vm, f"ha backups restore {slug} --homeassistant=false --app {APP}",
                    timeout=720)
                wait_until(vm, f"docker inspect -f '{{{{.State.Running}}}}' {CONTAINER}"
                           f" 2>/dev/null | grep -qx true || ha apps start {APP}")
                check_app(vm, "0.70.49", ["HATEST.AS"])
                print("Supervisor installation, upgrade, backup restore and rollback passed.")
        finally:
            server.shutdown()
            thread.join()


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), sys.argv[3])
