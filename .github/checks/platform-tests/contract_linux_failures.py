# Contract tests of the Linux driver on a system that fails: an error of the X server or of the session bus, a key that
# the keyboard does not offer, a mouse that another program holds, and a pointer that Mutter would not see move. They
# run the driver's own code on every system, on stand-ins for PyGObject and Xlib.
import importlib
import sys
import unittest
from types import ModuleType
from unittest import mock

from driver.driver_error import DriverError
from driver.point import Point
from driver.rectangle import Rectangle
from fakes.fake_accessible import FakeAccessible
from fakes.fake_atspi import fake_bindings
from fakes.fake_bus_error import FakeBusError
from fakes.fake_clock import FakeClock

XLIB = ("Xlib", "Xlib.display", "Xlib.protocol", "Xlib.protocol.event", "Xlib.xobject", "Xlib.xobject.drawable")
XLIB_ERRORS = ("BadWindow", "ConnectionClosedError", "DisplayError", "XError")


# The Linux driver on a system whose calls fail or have no effect.
class LinuxFailureTests(unittest.TestCase):
    # Loads the driver's modules on the stand-ins.
    def setUp(self) -> None:
        errors = ModuleType("Xlib.error")
        vars(errors).update({name: type(name, (Exception,), {}) for name in XLIB_ERRORS})
        bindings = fake_bindings(FakeAccessible())
        repository = bindings["gi.repository"]
        repository.GLib = mock.MagicMock(Error=FakeBusError)
        repository.Gio = mock.MagicMock()
        repository.Gio.bus_get_sync.side_effect = FakeBusError("no bus")
        self.closed = errors.ConnectionClosedError("the server left")

        modules = {**bindings, **{name: mock.MagicMock() for name in XLIB}, errors.__name__: errors}

        with mock.patch.dict(sys.modules, modules):
            self.other_window = importlib.import_module("linux.linux_other_window")
            self.mutter = importlib.import_module("linux.mutter_input_device")
            self.keys = importlib.import_module("linux.xtest_input_device")
            self.x_server = importlib.import_module("linux.x_server")

    # A fault: the X server ends the connection of the other window as it opens. The step fails as a driver does.
    def test_an_error_of_the_x_server_at_the_other_window_fails_as_a_driver_does(self) -> None:
        window = self.other_window.LinuxOtherWindow(mock.Mock())

        with (mock.patch.object(self.other_window, "Display", side_effect=self.closed),
            self.assertRaisesRegex(DriverError, "show the other window: ConnectionClosedError: the server left")):
            window.open_over(Rectangle(0, 0, 10, 10))

    # A fault: no session bus answers. The question for Mutter's pointer fails as a driver does.
    def test_a_missing_session_bus_fails_as_a_driver_does(self) -> None:
        with self.assertRaisesRegex(DriverError, "connect to the session bus: no bus"):
            self.mutter.has_mutter_pointer()

    # A pointer that already stands at the target goes to the pixel beside it first, and on to the target only once the
    # X server has it there, which is here at the second look. Each move starts in the corner of the screen.
    def test_a_pointer_at_the_target_goes_to_another_pixel_first(self) -> None:
        target, beside = (420, 300), (419, 300)
        corner = (self.mutter.FAR, self.mutter.FAR)
        self.mutter.Gio.bus_get_sync = mock.MagicMock()
        self.mutter.Gio.bus_get_sync().call_sync().unpack.return_value = ("session",)
        server = mock.Mock()
        server.pointer_position.side_effect = [target, target, beside, target]

        self.mutter.MutterInputDevice(server, FakeClock()).move_pointer(Point(*target))

        self.assertEqual([mock.call("(dd)", place) for place in (corner, beside, corner, beside, corner, target)],
            self.mutter.GLib.Variant.call_args_list)

    # The X server refuses the mouse to a window that does not show only while no program holds the mouse.
    def test_a_held_mouse_is_told_from_a_free_one(self) -> None:
        server = self.x_server.XServer()
        window = self.x_server.Display().screen().root.create_window()

        for answer, is_held in ((self.x_server.X.AlreadyGrabbed, True), (self.x_server.X.GrabNotViewable, False)):
            with self.subTest(is_held=is_held):
                window.grab_pointer.return_value = answer
                self.assertEqual(is_held, server.is_mouse_held())

    # A character that its key types only with Shift is refused, as on the other systems, and no key is sent.
    def test_a_key_that_needs_shift_is_refused(self) -> None:
        server = mock.Mock()
        server.key.return_value = (38, True)

        with self.assertRaisesRegex(DriverError, "types 'A' only with Shift held"):
            self.keys.XTestInputDevice(server, FakeClock()).press_key("A")

        server.fake_input.assert_not_called()
