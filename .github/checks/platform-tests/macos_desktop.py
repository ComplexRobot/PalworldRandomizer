# Live tests of the macOS driver on the published desktop app: real input posted into the system's input path, the
# app window's state and its controls read from the accessibility interface and the window server, each judged by
# what the system or the app reports. Run on the macOS runner with the executable's path in the variable APP.
import io
import os
import signal
import socket
import subprocess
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
from driver.permission_refused import PermissionRefused
from driver.point import Point
from driver.rectangle import Rectangle
from driver.role import Role
from driver.session import Session
from driver.show_state import ShowState
from driver.step_failure import StepFailure
from driver.window_state import WindowState
from macos.accessibility import Accessibility
from macos.app_window import AppWindow
from macos.core_foundation import CoreFoundation
from macos.core_graphics import POST_PERMISSION, CoreGraphics
from macos.desktop_app import DesktopApp, desktop_error_log
from macos.launched_process import LaunchedProcess
from macos.mac_desktop import mac_desktop
from macos.quartz_input_device import QuartzInputDevice

EXECUTABLE = Path(os.environ["APP"])
APP_TITLE = "Palworld Randomizer"
NEW_TAB_TITLE = "New Tab"
WINDOW_BUTTONS = ("close button", "minimize button", "full screen button")
WAIT_SECONDS = 10
PLANTED_ENTRY = "An entry the macOS driver tests planted in the error log"
SETTINGS_PAGE = "Settings"
MARGIN_POINTS = 4
TEXT_EDIT = Path("/System/Applications/TextEdit.app/Contents/MacOS/TextEdit")
CALCULATOR = "Calculator"
HELD_FAILURE = "a failure the test raises while the left button is held"


# The macOS driver on the published desktop app, one app start per test.
class MacDesktopDriverTests(unittest.TestCase):
    # A stand-in for the accessibility calls that reports the Accessibility permission refused whatever the system
    # grants, to simulate a refusal on a runner that grants it.
    class _SimulatedAccessibilityRefusal(Accessibility):
        # Reports the permission refused.
        def is_trusted(self) -> bool:
            return False

    # A stand-in for the CoreGraphics calls that reports posting input events refused whatever the system grants, to
    # simulate a refusal on a runner that grants it.
    class _SimulatedPostRefusal(CoreGraphics):
        # Reports the permission refused.
        def may_post(self) -> bool:
            return False

    # Prints the permissions the system grants this process, before the first test.
    @classmethod
    def setUpClass(cls) -> None:
        core = CoreFoundation()
        granted = {"Accessibility": Accessibility(core).is_trusted(), **CoreGraphics(core).permissions()}
        print("Permissions: " + ", ".join(f"{name} {'granted' if held else 'refused'}"
            for name, held in granted.items()), flush=True)

    # Builds the driver.
    def setUp(self) -> None:
        self.clock = Clock()
        self.desktop = mac_desktop(EXECUTABLE, self.clock)

    # A session of the test on the target that prints its evidence to the output.
    def session(self, output: TextIO = sys.stdout) -> Session:
        return Session(self.id(), self.desktop.target, self.clock, output)

    # Waits until the app window holds exactly one text box that accept takes, and returns it.
    def wait_for_text_box(self, session: Session, step: str, expected: str,
        accept: Callable[[Control], bool]) -> Control:
        boxes = session.waits.wait_until(step, f"one text box, {expected}",
            lambda: [control for control in session.read_controls().walk() if control.role is Role.TEXT_BOX],
            lambda found: len(found) == 1 and accept(found[0]), WAIT_SECONDS)
        return boxes[0]

    # Waits until accept takes the app window's state, and returns it.
    def wait_for_window(self, session: Session, step: str, expected: str,
        accept: Callable[[WindowState], bool]) -> WindowState:
        return session.waits.wait_until(step, expected, session.read_window, accept, WAIT_SECONDS)

    # Waits until the system reports the button or key down or up.
    def wait_for_held(self, session: Session, held: MouseButton | Key, down: bool) -> None:
        state = "down" if down else "up"
        session.waits.wait_until(f"{'press' if down else 'release'} {held.value}", f"{held.value} {state}",
            lambda: self.desktop.input_device.system_holds(held), lambda holds: holds == down, WAIT_SECONDS)

    # Types the text and waits until the text box holds the value.
    def type_into_text_box(self, session: Session, text: str, value: str) -> None:
        session.actions.type_text(text)
        self.wait_for_text_box(session, f"type {text!r}", f"holding {value!r}", lambda box: box.value == value)

    # Clicks the window's own button with the name while Option is held.
    def option_click_window_button(self, session: Session, name: str) -> None:
        button = _window_button(session.read_controls(), name)
        self.desktop.input_device.press_key(Key.ALT)

        try:
            session.actions.click(button.bounds.center)
        finally:
            self.desktop.input_device.release_key(Key.ALT)

    # The started app shows one window with the app's title, in the foreground, neither zoomed nor minimized, inside
    # the screen's area for windows.
    def test_the_started_app_window_is_shown_titled_and_in_the_foreground(self) -> None:
        with self.session() as session:
            window = session.read_window()
            area = self.desktop.app_kit.visible_area()
            self.assertEqual(APP_TITLE, window.title)
            self.assertTrue(window.visible)
            self.assertTrue(window.foreground)
            self.assertIs(ShowState.NORMAL, window.show_state)
            self.assertGreater(window.bounds.width, 0)
            self.assertGreater(window.bounds.height, 0)
            self.assertTrue(_inside(window.bounds, area), f"{window.bounds} inside {area}")

    # The controls hold the window's title, the first tab's title, the window's three buttons, buttons inside the
    # window and the one empty search box. Prints the tree as the accessibility interface reported it.
    def test_the_controls_hold_titles_window_buttons_and_the_empty_search_box(self) -> None:
        with self.session() as session:
            root = session.read_controls()
            window = session.read_window().bounds
            print("\n".join(root.outline(0)), flush=True)
            names = [control.name for control in root.walk()]
            buttons = [control for control in root.walk() if control.role is Role.BUTTON]
            self.assertEqual(APP_TITLE, root.name)
            self.assertIn(NEW_TAB_TITLE, names)
            self.assertEqual([""], [control.value for control in root.walk() if control.role is Role.TEXT_BOX])

            for name in WINDOW_BUTTONS:
                _window_button(root, name)

            for button in buttons:
                self.assertTrue(_inside(button.bounds, window), f"{button.name!r} at {button.bounds} in {window}")

    # The system reports the pointer at each point it is moved to: two corners of the area for windows and the
    # window's middle.
    def test_the_system_reports_the_pointer_at_each_point_it_is_moved_to(self) -> None:
        with self.session() as session:
            area = self.desktop.app_kit.visible_area()
            points = [Point(area.left, area.top), Point(area.left + area.width - 1, area.top + area.height - 1),
                session.read_window().bounds.center]

            for point in points:
                session.actions.move(point)
                where = self.desktop.graphics.pointer()
                self.assertEqual((round(point.left), round(point.top)), (round(where.left), round(where.top)))

    # A click on the New Tab page's Settings button opens that page in the tab: the page's search box goes.
    def test_a_click_on_a_page_button_opens_its_page(self) -> None:
        with self.session() as session:
            button = _button_holding(session.read_controls(), SETTINGS_PAGE)
            session.actions.click(button.bounds.center)
            session.waits.wait_until("click the Settings page button", "no search box",
                lambda: [control for control in session.read_controls().walk() if control.role is Role.TEXT_BOX],
                lambda boxes: not boxes, WAIT_SECONDS)

    # A click in the search box's margin gives it the keys, typed text reaches it, and Option+Left moves the caret back
    # a word, where the next typed text goes. The click lands beside the placeholder text, because on the runner a
    # click on that text left the box without the keys.
    def test_a_click_typed_text_and_option_left_reach_the_search_box(self) -> None:
        with self.session() as session:
            margin = _margin_point(self.wait_for_text_box(session, "find the search box", "shown", lambda _: True))
            session.actions.click(margin)
            self.wait_for_text_box(session, "click the search box", "with the keys", lambda box: box.focused)
            self.type_into_text_box(session, "alpha beta", "alpha beta")
            session.actions.press_keys(Key.ALT, Key.LEFT)
            self.type_into_text_box(session, "x", "alpha xbeta")

    # Command+T adds a tab: one more control named New Tab.
    def test_command_t_adds_a_tab(self) -> None:
        with self.session() as session:
            before = _count_named(session.read_controls(), NEW_TAB_TITLE)
            session.actions.press_keys(Key.COMMAND, "t")
            session.waits.wait_until("press Command+T", f"{before + 1} controls named {NEW_TAB_TITLE!r}",
                lambda: _count_named(session.read_controls(), NEW_TAB_TITLE), lambda count: count == before + 1,
                WAIT_SECONDS)

    # In a text box of TextEdit, a click gives the box the keys, typed text reaches it, Option+Left moves the caret
    # back a word, where the next typed text goes, and three clicks in a row select the line, so that the next text
    # replaces it.
    def test_clicks_typed_text_and_option_left_reach_a_text_editors_text_box(self) -> None:
        subprocess.run(["defaults", "write", "com.apple.TextEdit", "NSShowAppCentricOpenPanelInsteadOfUntitledFile",
            "-bool", "false"], check=True)
        self.desktop = mac_desktop(TEXT_EDIT, self.clock)

        with self.session() as session:
            center = self.wait_for_text_box(session, "find the text box", "shown", lambda _: True).bounds.center
            session.actions.click(center)
            self.wait_for_text_box(session, "click the text box", "with the keys", lambda box: box.focused)
            session.actions.press_keys(Key.COMMAND, "a")
            self.type_into_text_box(session, "Alpha beta", "Alpha beta")
            self.wait_for_text_box(session, "type 'Alpha beta'", "with the caret at its end",
                lambda box: box.caret == len("Alpha beta"))
            session.actions.press_keys(Key.ALT, Key.LEFT)
            self.wait_for_text_box(session, "press Option+Left", "with the caret before 'beta'",
                lambda box: box.caret == len("Alpha "))
            self.type_into_text_box(session, "x", "Alpha xbeta")
            self.clock.sleep(self.desktop.app_kit.double_click_seconds())
            session.actions.click(center, count=3)
            self.type_into_text_box(session, "Q", "Q")

    # The system reports a pressed button or key down until its release, and the session releases a button the case
    # still holds at its end, then stops the app.
    def test_held_buttons_and_keys_stay_down_until_released_and_the_session_releases_them(self) -> None:
        device = self.desktop.input_device

        with self.session() as session:
            center = self.wait_for_text_box(session, "find the search box", "shown", lambda _: True).bounds.center
            session.actions.press(center, MouseButton.MIDDLE)
            self.wait_for_held(session, MouseButton.MIDDLE, True)
            session.actions.release(MouseButton.MIDDLE)
            self.wait_for_held(session, MouseButton.MIDDLE, False)
            session.defer(lambda: device.release_key(Key.SHIFT))
            device.press_key(Key.SHIFT)
            self.wait_for_held(session, Key.SHIFT, True)
            device.release_key(Key.SHIFT)
            self.wait_for_held(session, Key.SHIFT, False)
            session.actions.press(center)
            self.wait_for_held(session, MouseButton.LEFT, True)

        self.assertFalse(device.system_holds(MouseButton.LEFT))
        self.assertFalse(self.desktop.app.is_running())

    # A character that the keyboard layout types only with Shift fails its press with a driver error, and the
    # Command pressed before it is released.
    def test_a_character_that_needs_shift_fails_with_a_driver_error_and_holds_nothing(self) -> None:
        with self.session() as session:
            with self.assertRaises(DriverError):
                session.actions.press_keys(Key.COMMAND, "A")

            self.wait_for_held(session, Key.COMMAND, False)

    # Option and a click on the window's full screen button zoom the window over the area for windows and back to
    # its place. A click on its minimize button takes it off the screen and the keys away, where typing fails its
    # step. Shown again, a click on it gives it the keys again.
    def test_the_window_state_follows_the_window_buttons_and_a_click_brings_it_to_the_foreground(self) -> None:
        with self.session() as session:
            before = session.read_window()
            self.option_click_window_button(session, "full screen button")
            zoomed = self.wait_for_window(session, "Option-click the full screen button", "zoomed",
                lambda window: window.show_state is ShowState.MAXIMIZED)
            self.assertEqual(_rounded(self.desktop.app_kit.visible_area()), _rounded(zoomed.bounds))
            self.option_click_window_button(session, "full screen button")
            self.wait_for_window(session, "Option-click the full screen button again", f"normal at {before.bounds}",
                lambda window: window.show_state is ShowState.NORMAL
                    and _rounded(window.bounds) == _rounded(before.bounds))
            session.actions.click(_window_button(session.read_controls(), "minimize button").bounds.center)
            self.wait_for_window(session, "click the minimize button", "minimized, off the screen, without the keys",
                lambda window: window.show_state is ShowState.MINIMIZED and not window.visible
                    and not window.foreground)

            with self.assertRaises(StepFailure):
                session.actions.type_text("x")

            self.desktop.window.set_minimized(False)
            self.wait_for_window(session, "show the window again", "normal on the screen",
                lambda window: window.show_state is ShowState.NORMAL and window.visible)
            center = self.wait_for_text_box(session, "find the search box", "shown", lambda _: True).bounds.center
            session.actions.click(center)
            self.wait_for_window(session, "click the window", "in the foreground", lambda window: window.foreground)

    # An entry the app adds to its error log during a case fails the case at its end, naming the entry, and the
    # evidence names it too.
    def test_an_entry_in_the_error_log_during_a_case_fails_the_case(self) -> None:
        evidence = io.StringIO()

        with self.assertRaises(StepFailure) as raised:
            with self.session(evidence):
                self.desktop.error_log.path.parent.mkdir(parents=True, exist_ok=True)

                with self.desktop.error_log.path.open("a", encoding="utf-8", newline="") as log:
                    log.write(f"{PLANTED_ENTRY}\n\n\n")

        self.assertIn(PLANTED_ENTRY, str(raised.exception))
        self.assertIn(f"Uncaught errors of the app:\n{PLANTED_ENTRY}", evidence.getvalue())

    # A case whose app is killed fails its next wait, naming the exit, and prints that evidence.
    def test_an_app_killed_during_a_case_fails_its_next_step(self) -> None:
        evidence = io.StringIO()

        with self.assertRaises((StepFailure, DriverError)) as raised:
            with self.session(evidence) as session:
                os.kill(self.desktop.process.process_id, signal.SIGKILL)
                self.wait_for_window(session, "read the window", "the window", lambda _: True)

        self.assertIn("exited", str(raised.exception))
        self.assertIn(str(raised.exception), evidence.getvalue())
        self.assertFalse(self.desktop.app.is_running())

    # While another app is in front, typing fails its step, naming the app window out of the foreground, and the
    # search box stays empty.
    def test_typing_while_another_app_is_in_front_fails_its_step(self) -> None:
        with self.session() as session:
            session.defer(lambda: subprocess.run(["killall", CALCULATOR], check=False))
            subprocess.run(["open", "-a", CALCULATOR], check=True)
            self.wait_for_window(session, f"open {CALCULATOR}", "the app window out of the foreground",
                lambda window: not window.foreground)

            with self.assertRaises(StepFailure) as raised:
                session.actions.type_text("x")

            self.assertIn("expected the app window in the foreground", str(raised.exception))
            self.wait_for_text_box(session, f"type while {CALCULATOR} is in front", "empty", lambda box: not box.value)

    # A case that fails while it holds the left button down has the button released and the app stopped at its end.
    def test_a_case_that_fails_while_a_button_is_held_has_it_released(self) -> None:
        with self.assertRaises(StepFailure) as raised:
            with self.session(io.StringIO()) as session:
                center = self.wait_for_text_box(session, "find the search box", "shown", lambda _: True).bounds.center
                session.actions.press(center)
                self.wait_for_held(session, MouseButton.LEFT, True)
                raise StepFailure("hold the left button", "nothing", HELD_FAILURE)

        self.assertEqual(HELD_FAILURE, raised.exception.observed)
        self.assertFalse(self.desktop.input_device.system_holds(MouseButton.LEFT))
        self.assertFalse(self.desktop.app.is_running())

    # A simulated refusal of the Accessibility permission fails the app's start with PermissionRefused, which names
    # the permission, and the app is stopped.
    def test_a_simulated_accessibility_refusal_fails_the_start_naming_it(self) -> None:
        core = CoreFoundation()
        process = LaunchedProcess(EXECUTABLE)
        window = AppWindow(self._SimulatedAccessibilityRefusal(core), core, process)
        app = DesktopApp(process, window, desktop_error_log(), self.clock)
        self.addCleanup(app.stop)

        with self.assertRaises(PermissionRefused) as raised:
            app.start()

        self.assertEqual("the system refused the permission Accessibility", str(raised.exception))

    # A simulated refusal to post input events fails a click with PermissionRefused, which names the permission.
    def test_a_simulated_refusal_to_post_input_fails_a_click_naming_it(self) -> None:
        device = QuartzInputDevice(self._SimulatedPostRefusal(CoreFoundation()), self.clock)

        with self.assertRaises(PermissionRefused) as raised:
            device.click(MouseButton.LEFT, 1)

        self.assertEqual(f"the system refused the permission {POST_PERMISSION}", str(raised.exception))

    # Once the app stopped, reading its window or controls fails with a driver error.
    def test_the_readers_fail_with_a_driver_error_once_the_app_stopped(self) -> None:
        with self.session():
            pass

        with self.assertRaises(DriverError):
            self.desktop.target.window_reader.read_window()

        with self.assertRaises(DriverError):
            self.desktop.target.control_reader.read_controls()

    # A start of an executable that does not exist fails with a driver error that names it.
    def test_a_start_of_a_missing_executable_fails_with_a_driver_error(self) -> None:
        missing = Path("missing", "PalworldRandomizer.Desktop")

        with self.assertRaises(DriverError) as raised:
            mac_desktop(missing, self.clock).app.start()

        self.assertIn(str(missing), str(raised.exception))

    # A start of an executable that exits without a window fails with a driver error, and its output stays readable.
    def test_an_executable_that_exits_without_a_window_fails_its_start(self) -> None:
        app = mac_desktop(Path("/bin/hostname"), self.clock).app

        with self.assertRaises(DriverError) as raised:
            app.start()

        self.assertIn("exited with code 0", str(raised.exception))
        self.assertFalse(app.is_running())
        self.assertEqual(socket.gethostname().casefold(), app.logs()["PalworldRandomizer.Desktop"].strip().casefold())


# The window's own button with the name, which the system draws.
def _window_button(root: Control, name: str) -> Control:
    found = [control for control in root.walk() if control.role is Role.BUTTON and control.name == name]

    if len(found) != 1:
        raise StepFailure(f"find the {name}", f"one {name}", f"{len(found)}")

    return found[0]


# The one button that holds a control with the name.
def _button_holding(root: Control, name: str) -> Control:
    found = [control for control in root.walk()
        if control.role is Role.BUTTON and any(held.name == name for held in control.walk())]

    if len(found) != 1:
        raise StepFailure(f"find the button holding {name!r}", "one button", f"{len(found)}")

    return found[0]


# The point in the middle of the text box's left margin, between its left edge and the first control it holds.
def _margin_point(box: Control) -> Point:
    inner = min((control.bounds.left for control in box.children), default=box.bounds.left + 2 * MARGIN_POINTS)
    return Point((box.bounds.left + inner) / 2, box.bounds.center.top)


# The number of controls with the name.
def _count_named(root: Control, name: str) -> int:
    return sum(1 for control in root.walk() if control.name == name)


# Whether the inner rectangle lies inside the outer one.
def _inside(inner: Rectangle, outer: Rectangle) -> bool:
    return (inner.left >= outer.left and inner.top >= outer.top and inner.left + inner.width <= outer.left + outer.width
        and inner.top + inner.height <= outer.top + outer.height)


# The rectangle's edges rounded to whole points.
def _rounded(rectangle: Rectangle) -> tuple[int, int, int, int]:
    return round(rectangle.left), round(rectangle.top), round(rectangle.width), round(rectangle.height)
