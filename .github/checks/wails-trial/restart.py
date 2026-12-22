# Usage: python -B restart.py <rounds> <name>=<executable>=<web view folder in the user's data>...
# Kills each host on Windows some time after its start, starts it again at once and prints whether the UI shows, how long
# that takes and how many web view processes were still there. Half of the rounds begin with a new folder for the web
# view, as on a fresh machine. Judges nothing. Needs psutil.
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import psutil

LIMIT_SECONDS = 25


# The web view processes that run now.
def web_views():
    return [one for one in psutil.process_iter(["name"]) if one.info["name"] == "msedgewebview2.exe"]


# Starts the host and waits for its UI. Returns the process and what came of it.
def start(executable, folder, number):
    path = Path(folder, f"{number}.txt")
    began = time.time()
    with path.open("wb") as output:
        host = subprocess.Popen([executable], stdout=output, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
    while time.time() - began < LIMIT_SECONDS:
        text = path.read_text("utf-8", errors="replace")
        if "Phase UIShown " in text:
            return host, f"UI after {round((time.time() - began) * 1000)} ms"
        if host.poll() is not None:
            errors = [line for line in text.splitlines() if "Error]" in line]
            return host, f"FAILED with exit code {host.poll()}: {errors[:1]}"
        time.sleep(.02)
    return host, f"FAILED, no UI in {LIMIT_SECONDS} s, last line {text.splitlines()[-1:]}"


def main(rounds, *hosts):
    failures = {}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        for number in range(int(rounds)):
            for name, executable, data in (host.split("=") for host in hosts):
                is_new, wait = number % 2 == 0, (.2, 1, 5)[number // 2 % 3]
                if is_new:
                    shutil.rmtree(Path(os.environ["LOCALAPPDATA"], data), ignore_errors=True)
                executable = str(Path(executable).resolve())
                host, first = start(executable, folder, f"{name}-{number}-first")
                time.sleep(wait)
                host.kill()
                left = len(web_views())
                host, second = start(executable, folder, f"{name}-{number}-second")
                failures[name] = failures.get(name, 0) + ("FAILED" in second)
                print(f"RESTART {name} {number}, {'new' if is_new else 'kept'} folder, killed {wait} s after its UI: "
                    f"{first}, then with {left} web view processes left: {second}", flush=True)
                host.kill()
                for one in web_views():
                    try:
                        one.kill()
                    except psutil.Error:
                        pass
                time.sleep(2)
    print(f"RESTART failures of {rounds} each: {failures}")


main(*sys.argv[1:])
