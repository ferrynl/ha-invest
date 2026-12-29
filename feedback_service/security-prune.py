"""Remove only optional, unused leaf packages; never force Essential removal."""
import subprocess

def run(*args):
    return subprocess.run(args, text=True, capture_output=True, check=True).stdout

# These command-line utilities are not used by either Python service.
for package in ('ncurses-bin', 'util-linux-extra', 'mount'):
    try:
        info = run('dpkg-query', '-W', '-f=${db:Status-Status} ${Essential} ${Priority}', package).split()
        if not info or info[0] != 'installed' or 'yes' in info or 'required' in info:
            continue
        plan = run('apt-get', '-s', 'purge', package)
        removed = [line.split()[1].split(':')[0] for line in plan.splitlines()
                   if line.startswith(('Remv ', 'Purg '))]
        if set(removed) == {package}:
            subprocess.run(['apt-get', '-y', 'purge', package], check=True)
    except subprocess.CalledProcessError:
        continue
