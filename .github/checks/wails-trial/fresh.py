# Usage: python -B fresh.py <executable> <kill or close>
# On a Windows machine, starts the host, ends it 5 seconds after its UI, and starts it again, and so on for two minutes. Prints what came of each start and the web view processes that ran
# before it. Judges nothing. Needs psutil.
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import psutil

LIMIT_SECONDS = 25
STARTS = 8


# Describes each process of the hosts and each web view process: its number, its parent, its kind and its age.
def web_views():
    found = []
    for one in psutil.process_iter(["name", "pid", "ppid", "cmdline", "create_time"]):
        if one.info["name"].startswith("PalworldRandomizer"):
            found.append(f"{one.info['name']} {one.info['pid']} for {time.time() - one.info['create_time']:.0f} s")
        if one.info["name"] == "msedgewebview2.exe":
            line = one.info["cmdline"] or []
            kind = next((part.removeprefix("--type=") for part in line if part.startswith("--type=")), "browser")
            found.append(f"{kind} {one.info['pid']} of {one.info['ppid']} "
                f"for {time.time() - one.info['create_time']:.0f} s")
            if kind == "browser" and not web_views.told:
                web_views.told = True
                print(f"Browser process: {line}")
    return found


web_views.told = False


# Starts the host and waits for its UI. Returns the process and what came of it.
def start(executable, path, limit):
    began = time.time()
    with path.open("wb") as output:
        host = subprocess.Popen([executable], stdout=output, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
    while time.time() - began < limit:
        text = path.read_text("utf-8", errors="replace")
        if "Phase UIShown " in text:
            return host, f"UI after {round((time.time() - began) * 1000)} ms"
        if host.poll() is not None:
            return host, f"FAILED, exit code {host.poll()}: {[one for one in text.splitlines() if 'Error]' in one][:1]}"
        time.sleep(.02)
    return host, f"FAILED, no UI in {limit} s, last line {text.splitlines()[-1:]}"


def main(executable, end):
    executable = str(Path(executable).resolve())
    print(f"Web views before the first start: {web_views()}")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        for number in range(STARTS):
            host, result = start(executable, Path(folder, f"{number}.txt"), 90 if number == 0 else LIMIT_SECONDS)
            print(f"FRESH start {number}: {result}", flush=True)
            time.sleep(5)
            print(f"  then {web_views()}")
            if host.poll() is None:
                if end == "close" and "FAILED" not in result:
                    subprocess.run(["taskkill", "/PID", str(host.pid)], check=False)
                    try:
                        host.wait(10)
                    except subprocess.TimeoutExpired:
                        print("  the host did not close")
                host.kill()
                host.wait()
            if number > 0:
                time.sleep(5)
            print(f"  after its end {web_views()}", flush=True)


main(*sys.argv[1:])
