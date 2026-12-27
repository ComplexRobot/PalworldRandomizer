# Contract tests of the double-click on the move area on Windows: how the driver learns that a window let go of the
# mouse, on a real window of the test process, and when the frame sends the second click, on fakes.
import ctypes
import sys
import unittest
from contextlib import nullcontext
from ctypes import wintypes
from types import SimpleNamespace
from unittest import mock

from driver.clock import Clock
from driver.input_actions import InputActions
from driver.point import Point
from driver.rectangle import Rectangle
from driver.step_failure import StepFailure
from driver.synchronizer import Synchronizer, wait_until
from driver.systems import WINDOWS
from fakes.fake_target import FakeTarget

AREA = Rectangle(100, 100, 300, 200)
WINDOW_CLASS = "PalworldRandomizerMouseWindow"
LIMIT_SECONDS = 10

# The handles of the app's window and of the web view in it.
APP_WINDOW = 7
WEB_VIEW = 8

# What the device gets for one click on the move area.
CLICK = ["move 10,20", "click left 1"]


# The releases of the mouse and the frame of Windows.
@unittest.skipUnless(sys.platform == WINDOWS, "the modules load the libraries of Windows")
class WindowsFrameTests(unittest.TestCase):
    # Double-clicks the move area at 10, 20 while the windows of the handles let go of the mouse. Fails as the step
    # does.
    def double_click(self, fake: FakeTarget, *released: int) -> None:
        from desktop import windows_frame

        fake.app.running = True
        session = SimpleNamespace(actions=InputActions(fake.input_device, fake.window_reader),
            waits=Synchronizer(fake.clock, fake.app))
        frame = windows_frame.WindowsFrame(lambda: AREA, lambda: APP_WINDOW)

        with (mock.patch.object(windows_frame, "watch_mouse_releases", lambda: nullcontext(lambda: list(released))),
            mock.patch.object(frame, "move_area", return_value=Point(10, 20))):
            frame.double_click_move_area(session, 1)

    # Windows names a window that let go of the mouse, and not while the window still has it.
    def test_a_window_that_lets_go_of_the_mouse_is_named(self) -> None:
        from windows import win32
        from windows.mouse_releases import watch_mouse_releases

        win32.register_window_class(WINDOW_CLASS)
        self.addCleanup(win32.unregister_window_class, WINDOW_CLASS)
        window = win32.create_pop_up_window(WINDOW_CLASS, AREA)
        self.addCleanup(ctypes.windll.user32.DestroyWindow, wintypes.HWND(window))

        with watch_mouse_releases() as released:
            ctypes.windll.user32.SetCapture(wintypes.HWND(window))
            self.assertNotIn(window, released())

            ctypes.windll.user32.ReleaseCapture()

            wait_until(Clock(), "let go of the mouse", f"the window {window}", released,
                lambda handles: window in handles, LIMIT_SECONDS)

    # The second click follows once the web view let go of the mouse.
    def test_the_second_click_follows_the_release_of_the_web_view(self) -> None:
        fake = FakeTarget()

        self.double_click(fake, APP_WINDOW, WEB_VIEW)

        self.assertEqual(CLICK * 2, fake.events)

    # A fault: only the app's own window lets go of the mouse. The step fails without a second click.
    def test_a_release_of_the_app_window_alone_brings_no_second_click(self) -> None:
        fake = FakeTarget()

        with self.assertRaisesRegex(StepFailure, "expected the web view to let go of the mouse within 0.5 seconds"):
            self.double_click(fake, APP_WINDOW)

        self.assertEqual(CLICK, fake.events)
