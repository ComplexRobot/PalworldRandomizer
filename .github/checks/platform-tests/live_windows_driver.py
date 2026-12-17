# Live tests of the Windows driver on the published desktop app: real input through SendInput, the app window's state
# from the window manager and its controls from UI Automation, each judged by what the system or the app reports.
import io
import os
import socket
import sys
import unittest
from collections.abc import Callable
from pathlib import Path
from typing import TextIO

from driver.clock import Clock
from driver.control import Control
from driver.driver_error import DriverError
from driver.key import Key
from driver.mouse_button import MouseButton
from driver.point import Point
from driver.role import Role
from driver.session import Session
from driver.show_state import ShowState
from driver.step_failure import StepFailure
from driver.window_state import WindowState
from windows import win32
from windows.focus_trace import FocusTrace
from windows.windows_app_process import WindowsAppProcess
from windows.windows_target import PUBLISHED_EXECUTABLE, windows_target

APP_TITLE = "Palworld Randomizer"
NEW_TAB_TITLE = "New Tab"
MIDDLE_TILE = "Pal Spawn Randomizer Generate"
SYSTEM_MENU = "System"
WAIT_SECONDS = 5
KEY_POLL_SECONDS = 0.05
LEFT_BUTTON = 0x01
MIDDLE_BUTTON = 0x04
SHIFT = 0x10
CONTROL = 0x11
MAXIMIZE = 3
MINIMIZE = 6
RESTORE = 9
PLANTED_ENTRY = "An entry the Windows driver tests planted in the error log"


# The Windows driver on the published desktop app, one app start per test.
class WindowsDriverTests(unittest.TestCase):
    # Builds the app and the target.
    def setUp(self) -> None:
        self.clock = Clock()
        self.app = WindowsAppProcess(PUBLISHED_EXECUTABLE, self.clock)
        self.target = windows_target(self.app, self.clock)

    # A session of the test on the target that prints its evidence to the output.
    def session(self, output: TextIO = sys.stdout) -> Session:
        return Session(self.id(), self.target, self.clock, output)

    # Waits until the app window holds exactly one text box that accept takes, and returns it.
    def wait_for_search_box(self, session: Session, step: str, expected: str,
        accept: Callable[[Control], bool]) -> Control:
        boxes = session.waits.wait_until(step, f"one text box, {expected}",
            lambda: [control for control in session.read_controls().walk() if control.role is Role.TEXT_BOX],
            lambda found: len(found) == 1 and accept(found[0]), WAIT_SECONDS)
        return boxes[0]

    # Waits until accept takes the app window's state, and returns it.
    def wait_for_window(self, session: Session, step: str, expected: str,
        accept: Callable[[WindowState], bool]) -> WindowState:
        return session.waits.wait_until(step, expected, session.read_window, accept, WAIT_SECONDS)

    # Waits until the system reports the virtual key or mouse button down or up.
    def wait_for_key(self, virtual_key: int, down: bool) -> None:
        deadline = self.clock.now() + WAIT_SECONDS

        while win32.is_down(virtual_key) != down:
            if self.clock.now() >= deadline:
                self.fail(f"virtual key 0x{virtual_key:02X} still {'up' if down else 'down'} after {WAIT_SECONDS} s")

            self.clock.sleep(KEY_POLL_SECONDS)

    # Prints for the focus trial how many controls carry the New Tab title and how many the
    # name of the tile at the window's middle, which a click on the tile opens.
    def print_page_counts(self, session: Session, label: str) -> None:
        names = [control.name for control in session.read_controls().walk()]
        print(f"FOCUS-TRACE page {label}: {names.count(NEW_TAB_TITLE)} New Tab titles, "
            f"{names.count(MIDDLE_TILE)} names of the middle tile", flush=True)

    # Clicks the middle of the search box and waits until it has the keys.
    def focus_search_box(self, session: Session) -> Point:
        center = self.wait_for_search_box(session, "find the search box", "shown", lambda _: True).bounds.center
        session.actions.click(center)
        self.wait_for_search_box(session, "click the search box", "with the keys", lambda box: box.focused)
        return center

    # Types the text and waits until the search box holds the value.
    def type_into_search_box(self, session: Session, text: str, value: str) -> None:
        session.actions.type_text(text)
        self.wait_for_search_box(session, f"type {text!r}", f"holding {value!r}", lambda box: box.value == value)

    # The started app shows one window with the app's title, in the foreground, neither maximized nor minimized, on
    # the screen.
    def test_the_started_app_window_is_shown_titled_and_in_the_foreground(self) -> None:
        with self.session() as session:
            window = session.read_window()
            screen = win32.virtual_screen()
            self.assertEqual(APP_TITLE, window.title)
            self.assertTrue(window.visible)
            self.assertTrue(window.foreground)
            self.assertIs(ShowState.NORMAL, window.show_state)
            self.assertGreater(window.bounds.width, 0)
            self.assertGreater(window.bounds.height, 0)
            self.assertGreaterEqual(window.bounds.left, screen.left)
            self.assertGreaterEqual(window.bounds.top, screen.top)
            self.assertLessEqual(window.bounds.left + window.bounds.width, screen.left + screen.width)
            self.assertLessEqual(window.bounds.top + window.bounds.height, screen.top + screen.height)

    # The controls hold the window's title, the first tab's title, buttons inside the window and the one empty search
    # box, without the system's hidden title bar and its System menu. Prints the tree as UI Automation reported it.
    def test_the_controls_hold_titles_buttons_and_the_empty_search_box_without_the_system_title_bar(self) -> None:
        with self.session() as session:
            root = session.read_controls()
            window = session.read_window().bounds
            print("\n".join(root.outline(0)))
            names = [control.name for control in root.walk()]
            buttons = [control.bounds for control in root.walk() if control.role is Role.BUTTON]
            self.assertEqual(APP_TITLE, root.name)
            self.assertIn(NEW_TAB_TITLE, names)
            self.assertNotIn(SYSTEM_MENU, names)
            self.assertEqual([""], [control.value for control in root.walk() if control.role is Role.TEXT_BOX])
            self.assertTrue(buttons)

            for button in buttons:
                self.assertGreaterEqual(button.left, window.left)
                self.assertGreaterEqual(button.top, window.top)
                self.assertLessEqual(button.left + button.width, window.left + window.width)
                self.assertLessEqual(button.top + button.height, window.top + window.height)

    # The system reports the pointer at each point it is moved to: two corners of the screen and the window's middle.
    def test_the_system_reports_the_pointer_at_each_point_it_is_moved_to(self) -> None:
        with self.session() as session:
            screen = win32.virtual_screen()
            points = [Point(screen.left, screen.top),
                Point(screen.left + screen.width - 1, screen.top + screen.height - 1),
                session.read_window().bounds.center]

            for point in points:
                session.actions.move(point)
                self.assertEqual((round(point.left), round(point.top)), win32.cursor_position())

    # A click gives the search box the keys, typed text reaches it, Left moves the caret and Shift with a character
    # key types the capital letter there.
    def test_a_click_typed_text_and_keys_reach_the_search_box(self) -> None:
        with self.session() as session:
            self.focus_search_box(session)
            self.type_into_search_box(session, "Spawn", "Spawn")
            session.actions.press_keys(Key.LEFT)
            session.actions.press_keys(Key.SHIFT, "r")
            self.wait_for_search_box(session, "press Left, then Shift+R", "holding 'SpawRn'",
                lambda box: box.value == "SpawRn")

    # One click in the search box only places the caret, so the next text adds to the value, and three clicks in a
    # row select the whole value, so the next text replaces it.
    def test_one_click_places_the_caret_and_three_clicks_select_all(self) -> None:
        with self.session() as session:
            center = self.focus_search_box(session)
            self.type_into_search_box(session, "Spawn", "Spawn")
            self.clock.sleep(win32.double_click_seconds())
            session.actions.click(center)
            session.actions.type_text("x")
            self.wait_for_search_box(session, "click once, then type 'x'", "holding 'Spawn' and 'x'",
                lambda box: sorted(box.value) == sorted("Spawnx"))
            self.clock.sleep(win32.double_click_seconds())
            session.actions.click(center, count=3)
            self.type_into_search_box(session, "Q", "Q")

    # The system reports a pressed button or key down until its release, and the session releases a button the case
    # still holds at its end, then stops the app.
    def test_held_buttons_and_keys_stay_down_until_released_and_the_session_releases_them(self) -> None:
        with self.session() as session:
            center = self.wait_for_search_box(session, "find the search box", "shown", lambda _: True).bounds.center
            session.actions.press(center, MouseButton.MIDDLE)
            self.wait_for_key(MIDDLE_BUTTON, True)
            session.actions.release(MouseButton.MIDDLE)
            self.wait_for_key(MIDDLE_BUTTON, False)
            session.defer(lambda: self.target.input_device.release_key(Key.SHIFT))
            self.target.input_device.press_key(Key.SHIFT)
            self.wait_for_key(SHIFT, True)
            self.target.input_device.release_key(Key.SHIFT)
            self.wait_for_key(SHIFT, False)
            session.actions.press(center)
            self.wait_for_key(LEFT_BUTTON, True)

        self.wait_for_key(LEFT_BUTTON, False)
        self.assertFalse(self.app.is_running())

    # A character that the keyboard layout types only with Shift fails its press with a driver error, and the
    # Control pressed before it is released.
    def test_a_character_that_needs_shift_fails_with_a_driver_error_and_holds_nothing(self) -> None:
        with self.session() as session:
            with self.assertRaises(DriverError):
                session.actions.press_keys(Key.CONTROL, "A")

            self.wait_for_key(CONTROL, False)

    # The window manager reports the window maximized over the work area, restored to its place, and minimized
    # without the keys, where typing fails its step. A click on the restored window gives it the keys again.
    def test_the_window_state_follows_the_window_and_a_click_brings_it_to_the_foreground(self) -> None:
        with self.session() as session:
            handle = self.app.window_handle()
            before = session.read_window()
            trace = FocusTrace(handle, self.clock)
            trace.record("at the app start", before.bounds.center)
            self.print_page_counts(session, "at the start")
            win32.show_window(handle, MAXIMIZE)
            maximized = self.wait_for_window(session, "maximize", "maximized",
                lambda window: window.show_state is ShowState.MAXIMIZED)
            self.assertEqual(win32.work_area(), maximized.bounds)
            win32.show_window(handle, RESTORE)
            self.wait_for_window(session, "restore", f"normal at {before.bounds}",
                lambda window: window.show_state is ShowState.NORMAL and window.bounds == before.bounds)
            win32.show_window(handle, MINIMIZE)
            self.wait_for_window(session, "minimize", "minimized and without the keys",
                lambda window: window.show_state is ShowState.MINIMIZED and not window.foreground)

            with self.assertRaises(StepFailure):
                session.actions.type_text("x")

            trace.record("before the restore", before.bounds.center)
            win32.show_window(handle, RESTORE)
            trace.record("right after the restore call", before.bounds.center)
            self.wait_for_window(session, "restore", "normal", lambda window: window.show_state is ShowState.NORMAL)
            trace.record("before the click", before.bounds.center)
            session.actions.click(session.read_window().bounds.center)
            trace.record("right after the click", before.bounds.center)

            try:
                self.wait_for_window(session, "click the window", "in the foreground",
                    lambda window: window.foreground)
            finally:
                trace.record("after the foreground wait", before.bounds.center)
                self.print_page_counts(session, "after the foreground wait")

    # An entry the app adds to its error log during a case fails the case at its end, naming the entry, and the
    # evidence names it too.
    def test_an_entry_in_the_error_log_during_a_case_fails_the_case(self) -> None:
        evidence = io.StringIO()

        with self.assertRaises(StepFailure) as raised:
            with self.session(evidence):
                self.app.error_log.parent.mkdir(parents=True, exist_ok=True)

                with self.app.error_log.open("a", encoding="utf-8", newline="") as log:
                    log.write(f"{PLANTED_ENTRY}\n\n\n")

        self.assertIn(PLANTED_ENTRY, str(raised.exception))
        self.assertIn(f"Uncaught errors of the app:\n{PLANTED_ENTRY}", evidence.getvalue())

    # Once the app stopped, reading its window or controls fails with a driver error.
    def test_the_readers_fail_with_a_driver_error_once_the_app_stopped(self) -> None:
        with self.session():
            pass

        with self.assertRaises(DriverError):
            self.target.window_reader.read_window()

        with self.assertRaises(DriverError):
            self.target.control_reader.read_controls()

    # A start of an executable that does not exist fails with a driver error that names it.
    def test_a_start_of_a_missing_executable_fails_with_a_driver_error(self) -> None:
        missing = Path("missing", "PalworldRandomizer.Desktop.exe")

        with self.assertRaises(DriverError) as raised:
            WindowsAppProcess(missing, self.clock).start()

        self.assertIn(str(missing), str(raised.exception))

    # A start of an executable that exits without a window fails with a driver error, and its output stays readable.
    def test_an_executable_that_exits_without_a_window_fails_its_start(self) -> None:
        app = WindowsAppProcess(Path(os.environ["SystemRoot"], "System32", "hostname.exe"), self.clock)

        with self.assertRaises(DriverError) as raised:
            app.start()

        self.assertIn("exited with code 0", str(raised.exception))
        self.assertFalse(app.is_running())
        self.assertEqual(socket.gethostname().casefold(), app.logs()["app"].strip().casefold())

