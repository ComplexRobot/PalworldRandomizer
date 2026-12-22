# Usage: python3 -B mutter_drag.py <executable>
# Drags the window under Mutter as a real pointer would, through the remote desktop interface of Mutter itself: XTEST
# reaches only Xwayland, and Mutter moves no window for a button that it did not see. Prints where the window went for
# drags of the move area, of an edge, of two corners and of the move area to the top of the screen. Fails, with the
# word Drag, when a drag had no effect.
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "platform-tests"))

from gi.repository import Gio, GLib
from linux.app_windows import AppWindows
from linux.x_server import XServer

NAME, PATH = "org.gnome.Mutter.RemoteDesktop", "/org/gnome/Mutter/RemoteDesktop"
LEFT_BUTTON = 0x110
bus = Gio.bus_get_sync(Gio.BusType.SESSION)


def call(path, interface, method, arguments=None):
    return bus.call_sync(NAME, path, interface, method, arguments, None, Gio.DBusCallFlags.NONE, 5000).unpack()


session, = call(PATH, NAME, "CreateSession")


def tell(method, arguments=None):
    call(session, f"{NAME}.Session", method, arguments)


def move(x, y):
    tell("NotifyPointerMotionRelative", GLib.Variant("(dd)", (x, y)))


# Drags from the point by the distance in 20 steps.
def drag(point, distance):
    move(-5000, -5000)
    time.sleep(.2)
    move(*point)
    time.sleep(.3)
    tell("NotifyPointerButton", GLib.Variant("(ib)", (LEFT_BUTTON, True)))
    time.sleep(.3)
    for _ in range(20):
        move(distance[0] / 20, distance[1] / 20)
        time.sleep(.03)
    time.sleep(.3)
    tell("NotifyPointerButton", GLib.Variant("(ib)", (LEFT_BUTTON, False)))
    time.sleep(1)


tell("Start")
server = XServer()
windows = AppWindows(server)
output = Path(tempfile.mkdtemp(), "output.txt")

with open(output, "wb") as file:
    process = subprocess.Popen([str(Path(sys.argv[1]).resolve())], stdout=file, stderr=subprocess.STDOUT)

while "Phase UIShown" not in output.read_text():
    time.sleep(.1)

time.sleep(1)


def bounds():
    return server.bounds(windows.only_window(process.pid))


failed = []
for name, point, distance in [
        ("the move area", lambda area: (area.left + area.width - 161, area.top + 20), (60, 40)),
        ("the lower right corner", lambda area: (area.left + area.width - 3, area.top + area.height - 3), (-80, -60)),
        ("the left edge", lambda area: (area.left + 2, area.top + area.height / 2), (40, 0)),
        ("the upper right corner", lambda area: (area.left + area.width - 3, area.top + 2), (-40, 40)),
        ("the move area to the top", lambda area: (area.left + area.width - 161, area.top + 20), (0, -400))]:
    before = bounds()
    drag(point(before), distance)
    after = bounds()
    print(f"DRAG {name} by {distance}: {before} -> {after}")
    if before == after:
        failed.append(name)

process.kill()
print(output.read_text())

if failed:
    sys.exit(f"::error::Drag: no effect on {failed}")
