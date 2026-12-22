# Usage: python3 -B live_gtk4.py <script> [argument...]
# Runs a script of live tests for a host on GTK 4. GTK 4 gives the accessibility interface each place inside the window,
# also where it is asked for the place on the screen, so this adds the place of the window that the X server names.
import runpy
import sys
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "platform-tests"))

from driver.rectangle import Rectangle
from linux.app_windows import AppWindows
from linux.atspi_control_reader import AtspiControlReader
from linux.x_server import XServer

read_inside_window = AtspiControlReader.read_controls


# The control with each place moved by the distance.
def moved(control, left, top):
    bounds = control.bounds
    return replace(control, bounds=Rectangle(bounds.left + left, bounds.top + top, bounds.width, bounds.height),
        children=tuple(moved(child, left, top) for child in control.children))


def read_controls(self):
    server = XServer()
    try:
        window = server.bounds(AppWindows(server).only_window(self._app.process_id))
    finally:
        server.close()
    return moved(read_inside_window(self), window.left, window.top)


AtspiControlReader.read_controls = read_controls
sys.argv = sys.argv[1:]
sys.path.insert(0, str(Path(sys.argv[0]).resolve().parent))
runpy.run_path(sys.argv[0], run_name="__main__")
