# Live tests of the Linux driver against the published desktop app that PALWORLD_EXECUTABLE names, in the session that
# linux_session.sh starts: Xvfb with xfwm4, or mutter with its Xwayland. Each test sends real input through XTEST and
# reads what the X server and the accessibility bus report back, never pictures.
import io
import json
import os
import subprocess
import sys
import unittest
from collections.abc import Callable
from pathlib import Path
from typing import TextIO

from Xlib import XK, X
from Xlib.display import Display
from Xlib.xobject.drawable import Window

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
from driver.synchronizer import wait_until
from driver.window_state import WindowState
from linux.app_windows import AppWindows
from linux.linux_app_process import LinuxAppProcess
from linux.linux_target import error_log_path, linux_target
from linux.x_server import XServer

EXECUTABLE = Path(os.environ["PALWORLD_EXECUTABLE"])
TITLE = "Palworld Randomizer"
LIMIT_SECONDS = 10
WORD = "palworldpalworld"
WORD_OFFSET = 40
EDGE_OFFSET = 4
HELD_BUTTONS = X.Button1Mask | X.Button2Mask
CLIENT_LIST = "_NET_CLIENT_LIST"
WINDOW_TITLE = "_NET_WM_NAME"
NEW_TAB = "New Tab"
MINIMIZE = "Minimize"


# A live test with one connection to the X server for the driver and one for reading the pointer and the keyboard,
# and a new Linux target for each test.
class LiveTest(unittest.TestCase):
    server: XServer
    state: Display

    # Connects to the X server twice.
    @classmethod
    def setUpClass(cls) -> None:
        cls.server = XServer()
        cls.addClassCleanup(cls.server.close)
        cls.state = Display()
        cls.addClassCleanup(cls.state.close)

    # Builds the target of the test.
    def setUp(self) -> None:
        self.clock = Clock()
        self.target = linux_target(self.server, EXECUTABLE, self.clock)

    # A session of the test on its target that prints its evidence to the output.
    def session(self, output: TextIO = sys.stdout) -> Session:
        return Session(self.id(), self.target, self.clock, output)

    # Waits until the app window holds exactly one control with the role, and the name when one is given, that accept
    # takes, and returns it.
    def only_control(self, session: Session, step: str, role: Role, name: str | None = None,
        accept: Callable[[Control], bool] = lambda control: True) -> Control:
        found = session.waits.wait_until(step, f"exactly one {role.value} {name or ''}",
            lambda: [control for control in session.read_controls().walk()
                if control.role is role and name in (None, control.name)],
            lambda controls: len(controls) == 1 and accept(controls[0]), LIMIT_SECONDS)
        return found[0]

    # Clicks the search box and waits until it has the focus.
    def click_search_box(self, session: Session) -> None:
        session.actions.click(self.only_control(session, "find the search box", Role.TEXT_BOX).bounds.center)
        self.only_control(session, "click the search box", Role.TEXT_BOX, accept=lambda box: box.focused)

    # Clicks the search box, waits until it has the focus, types the text and waits until the box holds it.
    def type_into_search_box(self, session: Session, text: str) -> Control:
        self.click_search_box(session)
        session.actions.type_text(text)
        return self.wait_for_text(session, f"type {text!r}", text)

    # Waits until the search box holds the text.
    def wait_for_text(self, session: Session, step: str, text: str) -> Control:
        return self.only_control(session, step, Role.TEXT_BOX, accept=lambda box: box.value == text)

    # Waits until the app window's state is one that accept takes.
    def wait_for_window(self, session: Session, step: str, expected: str,
        accept: Callable[[WindowState], bool]) -> WindowState:
        return session.waits.wait_until(step, expected, session.read_window, accept, LIMIT_SECONDS)

    # The place of the pointer and the buttons held, as the X server reports them.
    def pointer(self) -> tuple[Point, int]:
        reply = self.state.screen().root.query_pointer()
        return Point(reply.root_x, reply.root_y), reply.mask & HELD_BUTTONS

    # Whether the X server reports the key with the keysym name held down.
    def key_is_down(self, keysym_name: str) -> bool:
        keycode = self.state.keysym_to_keycode(XK.string_to_keysym(keysym_name))
        return bool(self.state.query_keymap()[keycode // 8] & (1 << keycode % 8))

    # Waits until the X server reports the pointer at the place with the buttons held.
    def wait_for_pointer(self, session: Session, step: str, place: Point, buttons: int) -> None:
        session.waits.wait_until(step, f"the pointer at {place} with the buttons {buttons} held", self.pointer,
            lambda pointer: pointer == (place, buttons), LIMIT_SECONDS)

    # Waits until the X server reports the buttons held, wherever the pointer is.
    def wait_for_buttons(self, session: Session, step: str, buttons: int) -> None:
        session.waits.wait_until(step, f"the buttons {buttons} held", lambda: self.pointer()[1],
            lambda held: held == buttons, LIMIT_SECONDS)

    # Waits until the X server reports no button held, once the session ended and stopped the app, so that no check of
    # the app runs before a read.
    def wait_for_no_button_after_session(self, step: str) -> None:
        wait_until(self.clock, step, "no button held", lambda: self.pointer()[1], lambda held: held == 0,
            LIMIT_SECONDS, lambda: None)

    # Waits until the title row holds the count of tabs titled New Tab, and returns their titles.
    def wait_for_tabs(self, session: Session, step: str, count: int) -> list[Control]:
        return session.waits.wait_until(step, f"{count} tabs titled {NEW_TAB} in the title row",
            lambda: self.tab_titles(session.read_controls()), lambda titles: len(titles) == count, LIMIT_SECONDS)

    # The controls named New Tab whose middle lies within the height of the drawn Minimize button, which sits in the
    # title row with the tabs.
    def tab_titles(self, root: Control) -> list[Control]:
        controls = list(root.walk())
        buttons = [control.bounds for control in controls if control.role is Role.BUTTON and control.name == MINIMIZE]

        if len(buttons) != 1:
            raise StepFailure("find the title row", f"one button named {MINIMIZE}", f"{len(buttons)}")

        row = buttons[0]
        return [control for control in controls
            if control.name == NEW_TAB and row.top <= control.bounds.center.top <= row.top + row.height]

    # Waits until the app shows the New Tab page in its only tab: one tab titled New Tab and one text box, the page's
    # search box.
    def wait_for_new_tab_page(self, session: Session, step: str) -> None:
        session.waits.wait_until(step, f"(tabs titled {NEW_TAB}, text boxes) (1, 1)",
            lambda: self.new_tab_page(session.read_controls()), lambda page: page == (1, 1), LIMIT_SECONDS)

    # The number of tabs titled New Tab and the number of text boxes among the controls.
    def new_tab_page(self, root: Control) -> tuple[int, int]:
        return len(self.tab_titles(root)), sum(1 for control in root.walk() if control.role is Role.TEXT_BOX)

    # Waits until the X server reports the key with the keysym name down, or up.
    def wait_for_key(self, session: Session, step: str, keysym_name: str, down: bool) -> None:
        session.waits.wait_until(step, f"{keysym_name} {'down' if down else 'up'}",
            lambda: self.key_is_down(keysym_name), lambda held: held == down, LIMIT_SECONDS)


# Real clicks and keys through XTEST, read back from the app's search box and from the X server.
class InputTests(LiveTest):
    # A click on the search box gives it the focus, and typed text reaches it.
    def test_a_click_focuses_the_search_box_and_typed_text_reaches_it(self) -> None:
        with self.session() as session:
            self.type_into_search_box(session, "pal")

    # Left moves the caret back one character, and a character key with Shift held types its capital.
    def test_a_key_moves_the_caret_and_a_character_key_with_shift_types_a_capital(self) -> None:
        with self.session() as session:
            self.type_into_search_box(session, "pal")
            session.actions.press_keys(Key.LEFT)
            session.actions.type_text("x")
            self.wait_for_text(session, "press Left and type x", "paxl")
            session.actions.press_keys(Key.SHIFT, "t")
            self.wait_for_text(session, "press Shift+t", "paxTl")

    # A character key with Control held reaches the text box as a shortcut: Control+A selects all of the text.
    def test_a_character_key_with_control_held_selects_all_text(self) -> None:
        with self.session() as session:
            self.type_into_search_box(session, "pal")
            session.actions.press_keys(Key.CONTROL, "a")
            session.actions.type_text("z")
            self.wait_for_text(session, "press Control+a and type z", "z")

    # Two clicks in a row on a word are a double-click, which selects the word, so the next character replaces it.
    def test_a_double_click_on_a_word_selects_it(self) -> None:
        with self.session() as session:
            box = self.type_into_search_box(session, WORD)
            session.actions.click(Point(box.bounds.left + WORD_OFFSET, box.bounds.center.top), count=2)
            session.actions.type_text("z")
            self.wait_for_text(session, "double-click the word and type z", "z")

    # A press held while the pointer moves drags a selection over the whole text, and the X server reports the button
    # down during the drag, the pointer where it was moved and the button up after the release.
    def test_a_held_button_drags_a_selection_over_the_text(self) -> None:
        with self.session() as session:
            box = self.type_into_search_box(session, WORD)
            end = Point(box.bounds.left + box.bounds.width - EDGE_OFFSET, round(box.bounds.center.top))
            start = Point(box.bounds.left + EDGE_OFFSET, round(box.bounds.center.top))
            session.actions.press(end)
            self.wait_for_pointer(session, "press at the end of the text", end, X.Button1Mask)
            session.actions.move(start)
            self.wait_for_pointer(session, "move to the start of the text", start, X.Button1Mask)
            session.actions.release()
            self.wait_for_pointer(session, "release at the start of the text", start, 0)
            session.actions.type_text("z")
            self.wait_for_text(session, "drag over the text and type z", "z")

    # Control+T reaches the app as its shortcut for a new tab, and a middle click on a tab reaches it as a close: the
    # title row shows one tab titled New Tab more, then one fewer.
    def test_control_t_adds_a_tab_and_a_middle_click_on_a_tab_closes_it(self) -> None:
        with self.session() as session:
            self.click_search_box(session)
            self.wait_for_tabs(session, "start", 1)
            session.actions.press_keys(Key.CONTROL, "t")
            tabs = self.wait_for_tabs(session, "press Control+t", 2)
            session.actions.click(tabs[0].bounds.center, MouseButton.MIDDLE)
            self.wait_for_tabs(session, "middle-click the first tab", 1)

    # A pressed key and a pressed middle button stay down at the X server until they are released.
    def test_a_pressed_key_and_middle_button_stay_down_until_released(self) -> None:
        device = self.target.input_device

        with self.session() as session:
            session.actions.move(self.only_control(session, "find the search box", Role.TEXT_BOX).bounds.center)
            device.press_key(Key.CONTROL)
            session.defer(lambda: device.release_key(Key.CONTROL))
            device.press_button(MouseButton.MIDDLE)
            session.defer(lambda: device.release_button(MouseButton.MIDDLE))
            self.wait_for_key(session, "press Control", "Control_L", True)
            self.wait_for_buttons(session, "press the middle button", X.Button2Mask)
            device.release_button(MouseButton.MIDDLE)
            device.release_key(Key.CONTROL)
            self.wait_for_key(session, "release Control", "Control_L", False)
            self.wait_for_buttons(session, "release the middle button", 0)


# The app window's state as the window manager reports it, changed by real clicks on the window's drawn buttons and on
# another window.
class WindowTests(LiveTest):
    # The app window opens shown, normal and with the app's title, and a click into it brings it to the foreground.
    def test_the_window_opens_shown_with_the_app_title_and_a_click_brings_it_to_the_foreground(self) -> None:
        with self.session() as session:
            window = session.read_window()
            self.assertEqual((TITLE, True, ShowState.NORMAL), (window.title, window.visible, window.show_state))
            self.assertGreater(window.bounds.width * window.bounds.height, 0)
            self.click_into_the_app(session)

    # Clicks the search box and waits until the app window is in the foreground.
    def click_into_the_app(self, session: Session) -> None:
        session.actions.click(self.only_control(session, "find the search box", Role.TEXT_BOX).bounds.center)
        self.wait_for_window(session, "click into the app window", "the app window in the foreground",
            lambda window: window.foreground)

    # A click on the drawn maximize button maximizes the window to a larger size, and a second click on it restores
    # the size the window had.
    def test_the_maximize_button_maximizes_and_restores_the_window(self) -> None:
        with self.session() as session:
            before = session.read_window()
            session.actions.click(self.only_control(session, "find Maximize", Role.BUTTON, "Maximize").bounds.center)
            self.wait_for_window(session, "click Maximize", "the window maximized and larger",
                lambda window: window.show_state is ShowState.MAXIMIZED and window.bounds.width > before.bounds.width)
            session.actions.click(self.only_control(session, "find Maximize again", Role.BUTTON,
                "Maximize").bounds.center)
            self.wait_for_window(session, "click Maximize again", "the window normal at its earlier size",
                lambda window: window.show_state is ShowState.NORMAL and (window.bounds.width, window.bounds.height)
                == (before.bounds.width, before.bounds.height))

    # A click on the drawn minimize button minimizes the window and takes it out of the foreground, so that no key is
    # sent.
    def test_the_minimize_button_minimizes_the_window(self) -> None:
        with self.session() as session:
            self.click_into_the_app(session)
            session.actions.click(self.only_control(session, "find Minimize", Role.BUTTON, MINIMIZE).bounds.center)
            self.wait_for_window(session, "click Minimize", "the window minimized and in the background",
                lambda window: (window.show_state, window.foreground) == (ShowState.MINIMIZED, False))

            with self.assertRaises(StepFailure):
                session.actions.type_text("pal")

    # A click on another window takes the foreground from the app window and leaves the app on its New Tab page, and a
    # click into the app window after the other window closed brings it back.
    def test_a_click_on_another_window_takes_the_foreground(self) -> None:
        record: dict[str, object] = {"session": os.environ.get("TRIAL_SESSION", "")}

        try:
            self.trial_case(record)
        finally:
            print("TRIAL " + json.dumps(record), flush=True)

    # TRIAL: the case with its measurements written into the record.
    def trial_case(self, record: dict[str, object]) -> None:
        with self.session() as session:
            self.click_into_the_app(session)
            app_window = AppWindows(self.server).only_window(self.target.app.process_id)  # type: ignore[attr-defined]
            app_frame = self.trial_frame(app_window)
            record["app_bounds"] = self.trial_rect(session.read_window().bounds)
            before = session.read_controls()
            record["page_before"] = self.trial_page(before)
            other = subprocess.Popen(["xmessage", "Another window"])
            session.defer(other.wait)
            session.defer(other.kill)
            other_window = session.waits.wait_until("open another window", "one shown managed window of another title",
                lambda: [window for window in self.server.values(CLIENT_LIST)
                    if self.server.text(WINDOW_TITLE, window) != TITLE and self.server.is_viewable(window)],
                lambda windows: len(windows) == 1, LIMIT_SECONDS)[0]
            bounds = self.server.bounds(other_window)
            point = Point(bounds.left + EDGE_OFFSET, bounds.top + EDGE_OFFSET)
            root = self.state.screen().root
            at_point = root.translate_coords(root, int(point.left), int(point.top)).child
            stack_before = [child.id for child in root.query_tree().children]
            session.actions.click(point)
            reply = root.query_pointer()
            other_frame = self.trial_frame(other_window)
            record["other_read"] = self.trial_rect(bounds)
            record["point"] = [point.left, point.top]
            record["control_at_point"] = self.trial_control_at(before, point)
            record["in_app"] = self.trial_inside(session.read_window().bounds, point)
            record["stack_before"] = self.trial_stack(stack_before, app_frame, other_frame)
            record["at_point_before"] = self.trial_name(at_point, app_frame, other_frame)
            record["under_after"] = self.trial_name(reply.child, app_frame, other_frame)
            record["pointer_after"] = [reply.root_x, reply.root_y]
            record["stack_after"] = self.trial_stack([child.id for child in root.query_tree().children], app_frame,
                other_frame)
            record["other_after_click"] = self.trial_rect(self.server.bounds(other_window))
            record["page_after_click"] = self.trial_page(session.read_controls())
            under = self.window_under_pointer(other_window)
            self.wait_for_window(session, "click the other window", "the app window in the background",
                lambda window: not window.foreground)
            record["other_after_background"] = self.trial_rect(self.server.bounds(other_window))
            record["page_after_background"] = self.trial_page(session.read_controls())
            self.wait_for_new_tab_page(session, f"keep the New Tab page after the click at {point} on the other "
                f"window, read at {bounds}, with the pointer over {under}")

            with self.assertRaises(StepFailure):
                session.actions.press_keys(Key.CONTROL, "t")

            other.kill()
            other.wait()
            record["page_after_kill"] = self.trial_page(session.read_controls())
            self.click_into_the_app(session)
            record["page_at_end"] = self.trial_page(session.read_controls())

    # TRIAL: the child of the root window that holds the window.
    def trial_frame(self, window: int) -> int:
        current = self.state.create_resource_object("window", window)
        root = self.state.screen().root.id

        while True:
            parent = current.query_tree().parent

            if parent.id == root:
                return current.id

            current = parent

    # TRIAL: the rectangle as a list.
    def trial_rect(self, bounds: Rectangle) -> list[float]:
        return [bounds.left, bounds.top, bounds.width, bounds.height]

    # TRIAL: whether the point lies within the bounds.
    def trial_inside(self, bounds: Rectangle, point: Point) -> bool:
        return (bounds.left <= point.left < bounds.left + bounds.width
            and bounds.top <= point.top < bounds.top + bounds.height)

    # TRIAL: the smallest control of the app whose bounds hold the point, with its role, name and bounds.
    def trial_control_at(self, root: Control, point: Point) -> list[object] | None:
        found = [control for control in root.walk() if self.trial_inside(control.bounds, point)
            and control.bounds.width * control.bounds.height > 0]

        if not found:
            return None

        control = min(found, key=lambda control: control.bounds.width * control.bounds.height)
        buttons = [[button.name, self.trial_rect(button.bounds)] for button in found if button.role is Role.BUTTON]
        return [control.role.value, control.name, self.trial_rect(control.bounds), buttons]

    # TRIAL: the places of the app's and the other window's frames among the root's children, bottom first.
    def trial_stack(self, children: list[int], app_frame: int, other_frame: int) -> list[int]:
        return [children.index(app_frame) if app_frame in children else -1,
            children.index(other_frame) if other_frame in children else -1, len(children)]

    # TRIAL: the window named as app, other, none or its id.
    def trial_name(self, child: object, app_frame: int, other_frame: int) -> str:
        if not isinstance(child, Window):
            return "none"

        return {app_frame: "app", other_frame: "other"}.get(child.id, f"{child.id:#x}")

    # TRIAL: the tab titles in the title row and the names of the text boxes.
    def trial_page(self, root: Control) -> list[object]:
        controls = list(root.walk())
        minimize = [control.bounds for control in controls if control.role is Role.BUTTON and control.name == MINIMIZE]
        row = minimize[0] if minimize else Rectangle(0, 0, 0, 0)
        generic = {"Panel", "ContainerFrame", "Grid", "StripView", "ContentPresenter", "StripEntriesPanel",
            "StripEntryView", "Border", "Image", "Popup", "WindowMoveHandle", "SymbolIcon", "Core", "Minimize",
            "Maximize", "Close"}
        titles = [control.name for control in controls if row.top <= control.bounds.center.top <= row.top + row.height
            and control.role is not Role.BUTTON and len(control.name) > 1 and control.name not in generic]
        return [titles, [control.name for control in controls if control.role is Role.TEXT_BOX]]

    # The managed window that holds the top-level window under the pointer, as the X server reports it: the app
    # window, the other window or the top-level window's id.
    def window_under_pointer(self, other_window: int) -> str:
        child = self.state.screen().root.query_pointer().child

        if not isinstance(child, Window):
            return "no window"

        if self.server.is_within(other_window, child.id):
            return f"the other window in {child.id:#x}"

        if any(self.server.is_within(window, child.id) for window in self.server.values(CLIENT_LIST)
            if self.server.text(WINDOW_TITLE, window) == TITLE):
            return f"the app window in {child.id:#x}"

        return f"the window {child.id:#x}"


# The app's process: its uncaught errors, its stop and a start that fails.
class AppTests(LiveTest):
    # An entry the app's error log gains after the start is an uncaught error, which fails the case at its end.
    def test_an_entry_added_to_the_error_log_is_an_uncaught_error_that_fails_the_case(self) -> None:
        entry = f"Planted by {self.id()}"
        evidence = io.StringIO()

        with self.assertRaises(StepFailure) as raised:
            with self.session(evidence):
                error_log_path().parent.mkdir(parents=True, exist_ok=True)

                with error_log_path().open("a", encoding="utf-8") as log:
                    log.write(f"{entry}\n\n\n")

                self.assertEqual((entry,), self.target.app.new_errors())

        self.assertIn(f"expected no uncaught error; last observed 1 uncaught errors: {entry}", str(raised.exception))
        self.assertIn(f"Uncaught errors of the app:\n{entry}\n", evidence.getvalue())

    # A stopped app leaves no process behind, its window and its frame can no longer be read, and a second stop does
    # nothing.
    def test_a_stopped_app_leaves_no_process_and_its_window_cannot_be_read(self) -> None:
        app = self.target.app
        self.assertIsInstance(app, LinuxAppProcess)
        self.addCleanup(app.stop)
        app.start()
        process_id = app.process_id
        self.assertTrue(app.is_running())
        app.stop()
        self.assertFalse(app.is_running())

        with self.assertRaises(ProcessLookupError):
            os.kill(process_id, 0)

        with self.assertRaises(DriverError):
            self.target.window_reader.read_window()

        with self.assertRaises(DriverError):
            self.target.control_reader.read_controls()

        app.stop()

    # The start of an executable that does not exist fails with a DriverError and leaves nothing running.
    def test_the_start_of_a_missing_executable_fails(self) -> None:
        target = linux_target(self.server, EXECUTABLE.with_name("missing"), self.clock)

        with self.assertRaises(DriverError):
            target.app.start()

        self.assertFalse(target.app.is_running())
        target.app.stop()

    # A case that fails with the button held prints its evidence from the live app, then releases the button at the
    # X server and stops the app.
    def test_a_failed_case_prints_live_evidence_releases_the_held_button_and_stops_the_app(self) -> None:
        evidence = io.StringIO()

        with self.assertRaises(StepFailure):
            with self.session(evidence) as session:
                session.actions.press(self.only_control(session, "find the search box", Role.TEXT_BOX).bounds.center)
                self.wait_for_buttons(session, "press on the search box", X.Button1Mask)
                raise StepFailure("hold the button", "a planted failure", "the button held")

        self.wait_for_no_button_after_session("end the failed case holding the button")
        self.assertFalse(self.target.app.is_running())
        lines = evidence.getvalue().splitlines()
        self.assertEqual(f"::error title={self.id()}::StepFailure: hold the button: expected a planted failure; last "
            "observed the button held", lines[0])
        self.assertIn("Controls of the app window:", lines)
        self.assertTrue(any(line.strip().startswith(f"button '{MINIMIZE}'") for line in lines))
        self.assertTrue(any(line.strip().startswith("textbox ") for line in lines))
        self.assertTrue(any(line.startswith(f"WindowState(title='{TITLE}'") for line in lines))
        self.assertIn("Output of app:", lines)
