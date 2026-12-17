# Live tests of the Windows driver on the published desktop app: real input through SendInput, the app window's state
# from the window manager and its controls from UI Automation, each judged by what the system or the app reports.
import io
import os
import socket
import sys
import threading
import unittest
from collections.abc import Callable
from pathlib import Path
from types import TracebackType
from typing import Self, TextIO

from driver.clock import Clock
from driver.control import Control
from driver.driver_error import DriverError
from driver.key import Key
from driver.mouse_button import MouseButton
from driver.point import Point
from driver.rectangle import Rectangle
from driver.role import Role
from driver.session import Session
from driver.show_state import ShowState
from driver.step_failure import StepFailure
from driver.window_state import WindowState
from windows import win32
from windows.windows_app_process import WindowsAppProcess
from windows.windows_target import PUBLISHED_EXECUTABLE, windows_target

APP_TITLE = "Palworld Randomizer"
NEW_TAB_TITLE = "New Tab"
TILE_NAME = "Pal Spawn Randomizer Generate"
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
TEST_WINDOW_CLASS = "PalworldRandomizerTestWindow"
TEST_WINDOW_WIDTH = 160
TEST_WINDOW_HEIGHT = 120


# A small window of the test process, top-most and off the taskbar, that can take the
# foreground from the app. A thread of its own handles its messages, so that the system can
# activate it while the test waits. A with statement shows it and closes it at its end.
class TestWindow:
    # Places the window at the bounds.
    def __init__(self, bounds: Rectangle) -> None:
        self._bounds = bounds
        self._handle = 0
        self._thread_id = 0
        self._failure: DriverError | None = None
        self._shown = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)

    # The window's handle.
    @property
    def handle(self) -> int:
        return self._handle

    # Where the window is on the screen.
    @property
    def bounds(self) -> Rectangle:
        return self._bounds

    # Shows the window. Fails when its thread could not show it within the wait.
    def __enter__(self) -> Self:
        self._thread.start()

        if not self._shown.wait(WAIT_SECONDS):
            raise DriverError(f"the test window was not shown within {WAIT_SECONDS} seconds")

        if self._failure is not None:
            raise self._failure

        return self

    # Closes the window and waits for its thread to end. Fails when the thread still runs
    # after the wait or failed.
    def __exit__(self, kind: type[BaseException] | None, failure: BaseException | None,
        traceback: TracebackType | None) -> None:
        win32.post_close(self._handle)
        win32.post_quit(self._thread_id)
        self._thread.join(WAIT_SECONDS)

        if self._thread.is_alive():
            raise DriverError(f"the test window's thread still ran {WAIT_SECONDS} seconds after its close")

        if self._failure is not None:
            raise self._failure

    # Registers the window's class, shows the window, handles its messages until it is told
    # to quit, and removes the class again.
    def _run(self) -> None:
        self._thread_id = win32.current_thread_id()

        try:
            win32.register_window_class(TEST_WINDOW_CLASS)

            try:
                self._handle = win32.create_pop_up_window(TEST_WINDOW_CLASS, self._bounds)
                self._shown.set()
                win32.run_messages()
            finally:
                win32.unregister_window_class(TEST_WINDOW_CLASS)
        except DriverError as error:
            self._failure = error
        finally:
            self._shown.set()


# The bounds of the test window in the bottom right corner of the work area.
def corner_bounds() -> Rectangle:
    area = win32.work_area()
    return Rectangle(area.left + area.width - TEST_WINDOW_WIDTH, area.top + area.height - TEST_WINDOW_HEIGHT,
        TEST_WINDOW_WIDTH, TEST_WINDOW_HEIGHT)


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

    # Waits until the app window shows one control named as the tile, and returns the middle of that control.
    def find_tile(self, session: Session) -> Point:
        tiles = session.waits.wait_until("find the tile", f"one control named {TILE_NAME!r}",
            lambda: [control for control in session.read_controls().walk() if control.name == TILE_NAME],
            lambda found: len(found) == 1, WAIT_SECONDS)
        return tiles[0].bounds.center

    # Checks that the window is the top-level window at the point, clicks there and waits until
    # the window holds the foreground.
    def click_to_foreground(self, session: Session, window: int, point: Point, step: str) -> None:
        self.check_window_at(window, point, step)
        session.actions.click(point)
        self.wait_for_foreground(session, window, step)

    # Fails the step, naming the window found, unless the window is the top-level window at
    # the point.
    def check_window_at(self, window: int, point: Point, step: str) -> None:
        at_point = win32.window_at(point)

        if at_point != window:
            raise StepFailure(step, f"{win32.describe(window)} at {point} before the click", win32.describe(at_point))

    # Fails the step, naming the window found, unless another window than the window holds the
    # foreground.
    def check_not_in_foreground(self, window: int, step: str) -> None:
        foreground = win32.foreground_window()

        if foreground == window:
            raise StepFailure(step, f"another window than {win32.describe(window)} in the foreground before the click",
                win32.describe(foreground))

    # Waits until the window holds the foreground, naming the window that held it last when it does not.
    def wait_for_foreground(self, session: Session, window: int, step: str) -> None:
        expected = win32.describe(window)
        session.waits.wait_until(step, f"{expected} in the foreground",
            lambda: win32.describe(win32.foreground_window()), lambda found: found == expected, WAIT_SECONDS)

    # Waits until the app shows the tile's page in place of the New Tab page.
    def wait_for_tile_page(self, session: Session, step: str) -> None:
        session.waits.wait_until(step, f"the {TILE_NAME!r} page in place of the New Tab page",
            lambda: [control.name for control in session.read_controls().walk()],
            lambda names: NEW_TAB_TITLE not in names and TILE_NAME in names, WAIT_SECONDS)

    # While a window of the test process in a corner of the work area holds the foreground,
    # a click on a tile of the app window brings the app to the foreground, and the app opens
    # the tile's page.
    def test_a_click_brings_the_app_from_behind_a_test_window_to_the_foreground_and_opens_the_tile(self) -> None:
        with self.session() as session, TestWindow(corner_bounds()) as test_window:
            corner = test_window.bounds.center
            self.click_to_foreground(session, test_window.handle, corner, "click the test window")
            step = f"click the {TILE_NAME!r} tile"
            window = self.app.window_handle()
            tile = self.find_tile(session)
            self.check_not_in_foreground(window, step)
            self.click_to_foreground(session, window, tile, step)
            self.wait_for_tile_page(session, step)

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

    # The window manager reports the window maximized over the work area, restored to its place, minimized without
    # the keys, where typing fails its step, and restored again.
    def test_the_window_state_follows_maximize_restore_and_minimize_where_typing_fails(self) -> None:
        with self.session() as session:
            handle = self.app.window_handle()
            before = session.read_window()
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

            win32.show_window(handle, RESTORE)
            self.wait_for_window(session, "restore", "normal", lambda window: window.show_state is ShowState.NORMAL)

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

    # Planted fault: the checks before the click on the tile pass, but the click goes to the
    # test window, which keeps the foreground.
    def test_with_planted_fault_a_click_outside_the_app(self) -> None:
        with self.session() as session, TestWindow(corner_bounds()) as test_window:
            corner = test_window.bounds.center
            self.click_to_foreground(session, test_window.handle, corner, "click the test window")
            step = "click outside the app"
            window = self.app.window_handle()
            self.check_window_at(window, self.find_tile(session), step)
            self.check_not_in_foreground(window, step)
            session.actions.click(corner)
            self.wait_for_foreground(session, window, step)

    # Planted fault: the test window covers the tile, so the check before the click on the
    # tile finds the test window there.
    def test_with_planted_fault_the_test_window_over_the_click_point(self) -> None:
        with self.session() as session:
            tile = self.find_tile(session)
            bounds = Rectangle(tile.left - TEST_WINDOW_WIDTH / 2, tile.top - TEST_WINDOW_HEIGHT / 2,
                TEST_WINDOW_WIDTH, TEST_WINDOW_HEIGHT)

            with TestWindow(bounds) as test_window:
                self.click_to_foreground(session, test_window.handle, tile, "click the test window")
                step = "click the tile"
                window = self.app.window_handle()
                self.check_not_in_foreground(window, step)
                self.click_to_foreground(session, window, tile, step)

    # Planted fault: the old order, a click on the window's middle right after the restore
    # from minimized, as the window state test ran before the split.
    def test_with_planted_fault_the_old_minimize_then_click_order(self) -> None:
        with self.session() as session:
            handle = self.app.window_handle()
            before = session.read_window()
            win32.show_window(handle, MAXIMIZE)
            self.wait_for_window(session, "maximize", "maximized",
                lambda window: window.show_state is ShowState.MAXIMIZED)
            win32.show_window(handle, RESTORE)
            self.wait_for_window(session, "restore", f"normal at {before.bounds}",
                lambda window: window.show_state is ShowState.NORMAL and window.bounds == before.bounds)
            win32.show_window(handle, MINIMIZE)
            self.wait_for_window(session, "minimize", "minimized and without the keys",
                lambda window: window.show_state is ShowState.MINIMIZED and not window.foreground)

            with self.assertRaises(StepFailure):
                session.actions.type_text("x")

            win32.show_window(handle, RESTORE)
            self.wait_for_window(session, "restore", "normal", lambda window: window.show_state is ShowState.NORMAL)
            session.actions.click(session.read_window().bounds.center)
            self.wait_for_window(session, "click the window", "in the foreground", lambda window: window.foreground)

