# Usage: python3 -B mutter_drag.py
# Runs the drags of live_desktop.py and live_trial.py on the desktop host that DESKTOP_APP names with a pointer of
# Mutter's own, through its interface org.gnome.Mutter.RemoteDesktop. Input of XTEST reaches the X clients of Xwayland
# only, so that Mutter knows of no pressed button and starts no drag that a client asks it for. Needs PyGObject.
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "platform-tests"))
sys.path.insert(0, str(Path(__file__).parent))

import live_desktop
import live_trial
from driver.mouse_button import MouseButton
from gi.repository import Gio, GLib
from linux.x_server import XServer
from linux.xtest_input_device import XTestInputDevice

NAME = "org.gnome.Mutter.RemoteDesktop"
LEFT_BUTTON = 0x110
FAR = -10000.0


# The pointer of Mutter, with the keys of XTEST.
class MutterInputDevice(XTestInputDevice):
    def __init__(self, server):
        super().__init__(server)
        self._bus = Gio.bus_get_sync(Gio.BusType.SESSION)
        self._session, = self._call("/org/gnome/Mutter/RemoteDesktop", NAME, "CreateSession")
        self._notify("Start")

    def _call(self, path, interface, method, arguments=None):
        return self._bus.call_sync(NAME, path, interface, method, arguments, None, Gio.DBusCallFlags.NONE, 5000, None)

    def _notify(self, method, arguments=None):
        self._call(self._session, NAME + ".Session", method, arguments)

    def _move_by(self, left, top):
        self._notify("NotifyPointerMotionRelative", GLib.Variant("(dd)", (left, top)))

    # Moves from the corner of the screen, because the interface takes distances only. A held button moves by the
    # distance from the last point instead.
    def move_pointer(self, point):
        if self._held:
            self._move_by(point.left - self._point.left, point.top - self._point.top)
        else:
            self._move_by(FAR, FAR)
            self._move_by(float(point.left), float(point.top))
        self._point = point

    _held = False

    def press_button(self, button):
        self._held = True
        self._notify("NotifyPointerButton", GLib.Variant("(ib)", (LEFT_BUTTON, True)))

    def release_button(self, button):
        self._held = False
        self._notify("NotifyPointerButton", GLib.Variant("(ib)", (LEFT_BUTTON, False)))

    def click(self, button, count):
        for _ in range(count):
            self.press_button(MouseButton.LEFT)
            self.release_button(MouseButton.LEFT)


# The drags of the window, with Mutter's pointer.
class MutterTests(live_trial.TrialTests):
    def setUp(self):
        super().setUp()
        object.__setattr__(self.target, "input_device", MutterInputDevice(XServer()))

    test_a_drag_of_an_edge_resizes_the_window = live_desktop.DesktopTests.test_a_drag_of_an_edge_resizes_the_window
    test_a_drag_of_the_move_area_moves_the_window = \
        live_desktop.DesktopTests.test_a_drag_of_the_move_area_moves_the_window


if __name__ == "__main__":
    suite = unittest.TestSuite(map(MutterTests, ["test_a_drag_of_an_edge_resizes_the_window",
        "test_a_drag_of_the_move_area_moves_the_window", "test_a_drag_to_the_top_maximizes",
        "test_each_edge_resizes_the_window"]))
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
