# Usage: python3 -B scroll.py <name>=<executable>...
# Opens the page of 10,000 rows in each host on Linux, turns the wheel over it and prints how the frames came at rest
# and while it scrolled, beside the refresh rate that the X server names. Fails, with the word Scroll, when a host
# writes no rate or did not scroll.
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import psutil
from Xlib import X, display
from Xlib.ext import xtest

os.environ["TRIAL_PAGE"] = "app://localhost/scroll.html"
CENTER = (640, 400)
WHEEL_DOWN = 5
LIMIT_SECONDS = 60


def lines_of(path):
    return [line for line in path.read_text("utf-8", errors="replace").splitlines() if line.startswith("Phase Frames-")]


print(subprocess.run(["xrandr"], capture_output=True, text=True).stdout)
screen = display.Display()
faults = []

for host in sys.argv[1:]:
    name, executable = host.split("=", 1)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        path = Path(folder, "output.txt")
        with open(path, "wb") as output:
            process = psutil.Popen([str(Path(executable).resolve())], stdout=output, stderr=subprocess.STDOUT)
        started = time.time()
        while not lines_of(path) and time.time() - started < LIMIT_SECONDS:
            time.sleep(.1)
        xtest.fake_input(screen, X.MotionNotify, x=CENTER[0], y=CENTER[1])
        screen.sync()
        turned = time.time()
        while len(lines_of(path)) < 2 and time.time() - turned < 15:
            for kind in (X.ButtonPress, X.ButtonRelease):
                xtest.fake_input(screen, kind, WHEEL_DOWN)
            screen.sync()
            time.sleep(1 / 60)
        for line in lines_of(path):
            print(f"SCROLL {name}: {line}")
        if len(lines_of(path)) < 2 or "scrolled=0" in lines_of(path)[-1]:
            faults.append(f"{name}: {path.read_text()}")
        for one in [*process.children(recursive=True), process]:
            one.kill()

if faults:
    sys.exit("::error::Scroll: a host did not scroll: " + "; ".join(faults))
