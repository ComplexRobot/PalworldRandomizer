# Usage: python3 -B scroll.py <executable>
# Prints the refresh rate that the X server names and the intervals between the frames of a page of 10,000 rows in the
# host, at rest and while the wheel turns for TURN_SECONDS under the pointer. Judges nothing.
import os
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "platform-tests"))

from Xlib import X
from linux.x_server import XServer

WHEEL_DOWN = 5
TURN_SECONDS = 5
NOTCH_SECONDS = .02
output = Path(os.environ["RUNNER_TEMP"], "scroll.txt")


# Waits until the host wrote the text.
def wait_for(text):
    deadline = time.time() + 60
    while text not in output.read_text():
        if time.time() > deadline:
            sys.exit(f"::error::Scroll: no line with {text!r}: {output.read_text()}")
        time.sleep(.1)


print(subprocess.run(["xrandr", "--current"], capture_output=True, text=True).stdout)
print(f"{os.cpu_count()} processors, load {os.getloadavg()}")
with output.open("wb") as written:
    host = subprocess.Popen([sys.argv[1]], stdout=written, stderr=subprocess.STDOUT,
        env={**os.environ, "TRIAL_PAGE": "rows.html"})
try:
    wait_for("UIShown")
    server = XServer()
    server.fake_input(X.MotionNotify, 0, 640, 400)
    end = time.time() + TURN_SECONDS
    while time.time() < end:
        server.fake_input(X.ButtonPress, WHEEL_DOWN)
        server.fake_input(X.ButtonRelease, WHEEL_DOWN)
        time.sleep(NOTCH_SECONDS)
    wait_for("turned")
finally:
    host.kill()
print("\n".join(line for line in output.read_text().splitlines() if "Frames" in line).replace("_", " "))
