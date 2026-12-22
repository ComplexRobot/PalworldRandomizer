# Usage: python3 -B scroll.py <name>=<executable>...
# Shows the page rows.html, which holds 10,000 rows, in each host and prints how many frames a second it draws, first
# while its script scrolls it and then, in a session that takes input, while the wheel turns. Prints the refresh rate of
# the screen beside them. Fails when a page tells no frames. Needs python-xlib.
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

SCRIPT_SECONDS = 9
WHEEL_SECONDS = 6
WHEEL_DOWN = 5
FRAMES = re.compile(r"Frames by the (\w+): (\d+) in (\d+) ms, interval median (\S+) 95% (\S+) most (\S+) ms, "
    r"scrolled (-?\d+)")


# Turns the wheel down 100 times a second in the middle of the screen.
def turn_wheel(display):
    from Xlib import X
    size = display.screen().root.get_geometry()
    display.xtest_fake_input(X.MotionNotify, 0, x=size.width // 2, y=size.height // 2)
    ends = time.time() + WHEEL_SECONDS
    while time.time() < ends:
        display.xtest_fake_input(X.ButtonPress, WHEEL_DOWN)
        display.xtest_fake_input(X.ButtonRelease, WHEEL_DOWN)
        display.sync()
        time.sleep(.01)


def main(*hosts):
    has_input = "x11" in os.environ.get("GDK_BACKEND", "x11")
    display = None
    if has_input:
        from Xlib.display import Display
        display = Display()
        subprocess.run(["xrandr"], check=False)
    failed = False
    for name, executable in (host.split("=", 1) for host in hosts):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
            path = Path(folder, "output.txt")
            with open(path, "wb") as output:
                process = subprocess.Popen([str(Path(executable).resolve())], stdout=output, stderr=subprocess.STDOUT,
                    env=os.environ | {"TRIAL_PAGE": str(Path(__file__).with_name("rows.html").resolve())})
            time.sleep(SCRIPT_SECONDS)
            if has_input:
                turn_wheel(display)
            process.kill()
            process.wait()
            text = path.read_text("utf-8", errors="replace")
        found = [one for one in FRAMES.findall(text) if int(one[6]) > 0]
        failed |= not found
        for moved_by in ("script", "wheel"):
            # The first second holds the start, and the last may hold the end of the wheel.
            for one in [one for one in found if one[0] == moved_by][1:-1]:
                print(f"SCROLL {name} by the {moved_by}: {int(one[1]) / int(one[2]) * 1000:.0f} frames a second, "
                    f"interval median {one[3]} 95% {one[4]} most {one[5]} ms, {one[6]} pixels", flush=True)
        if not found:
            print(f"::error::Scroll: {name} told no frames: {text}")
    sys.exit(failed)


main(*sys.argv[1:])
