# The driver of the Linux checks for hosts and sessions that differ from #369's: controls whose places count from the
# window, as GTK 4 tells them, and input that goes through Mutter instead of the X server.
import os
from dataclasses import replace

from linux import linux_target as module
from linux.xtest_input_device import XTestInputDevice

# The code of the left and the middle button in Linux's input events.
BUTTON_CODES = {"LEFT": 0x110, "MIDDLE": 0x112}
FAR = 10000.0


# Moves the places of the controls by the place of the window.
class WindowControlReader:
    def __init__(self, controls, windows):
        self._controls = controls
        self._windows = windows

    def read_controls(self):
        origin = self._windows.read_window().bounds
        return self._moved(self._controls.read_controls(), origin.left, origin.top)

    def _moved(self, control, left, top):
        bounds = replace(control.bounds, left=control.bounds.left + left, top=control.bounds.top + top)
        return replace(control, bounds=bounds, children=tuple(self._moved(one, left, top) for one in control.children))


# Moves the pointer and presses its buttons as a remote desktop of Mutter, which Mutter handles as it does a real mouse.
class MutterInputDevice(XTestInputDevice):
    def __init__(self, server):
        super().__init__(server)
        from gi.repository import Gio, GLib
        self._variant = GLib.Variant
        self._bus = Gio.bus_get_sync(Gio.BusType.SESSION)
        self._session = self._ask("/org/gnome/Mutter/RemoteDesktop", "org.gnome.Mutter.RemoteDesktop",
            "CreateSession")[0]
        self._tell("Start")
        self._tell("NotifyPointerMotionRelative", "(dd)", -FAR, -FAR)
        self._place = (0, 0)

    def move_pointer(self, point):
        left, top = round(point.left), round(point.top)
        self._tell("NotifyPointerMotionRelative", "(dd)", float(left - self._place[0]), float(top - self._place[1]))
        self._place = (left, top)

    def press_button(self, button):
        self._tell("NotifyPointerButton", "(ib)", BUTTON_CODES[button.name], True)

    def release_button(self, button):
        self._tell("NotifyPointerButton", "(ib)", BUTTON_CODES[button.name], False)

    def _tell(self, method, kind="()", *values):
        self._ask(self._session, "org.gnome.Mutter.RemoteDesktop.Session", method, kind, *values)

    def _ask(self, path, interface, method, kind="()", *values):
        return self._bus.call_sync("org.gnome.Mutter.RemoteDesktop", path, interface, method,
            self._variant(kind, values), None, 0, -1, None).unpack()


# Lets the driver follow TRIAL_ORIGIN, for places that count from the window, and TRIAL_MUTTER, for input by Mutter.
def install():
    if os.environ.get("TRIAL_MUTTER"):
        module.XTestInputDevice = MutterInputDevice

    if os.environ.get("TRIAL_ORIGIN"):
        make = module.linux_target

        def make_target(*arguments):
            target = make(*arguments)
            return replace(target, control_reader=WindowControlReader(target.control_reader, target.window_reader))

        module.linux_target = make_target
