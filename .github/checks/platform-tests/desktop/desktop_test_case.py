import shutil
import sys
import unittest
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path

from cases.case_context import CaseContext
from cases.locators import Locators
from cases.shortcuts import MARK_ALL
from cases.supplies import Supplies
from desktop.app_state import save_app_state
from desktop.kept_files import keep_game_files
from desktop.limits import START_SECONDS, WAIT_SECONDS
from desktop.setup_texts import holds_each, other_texts, setup_texts
from desktop.this_system import this_system
from desktop.window_frame import ROW_HEIGHT
from desktop.window_steps import controls
from driver.app_data import CLOSE_MESSAGE, program_folder
from driver.clock import Clock
from driver.control import Control
from driver.desktop_executable import desktop_executable
from driver.desktop_target import DesktopTarget
from driver.key import Key
from driver.phases import APP_ANSWERED, UI_SHOWN
from driver.role import Role
from driver.session import Session
from driver.synchronizer import wait_until
from driver.window_state import WindowState


# A test of the published desktop app through the platform driver of the system that it runs on. It starts the app that
# DESKTOP_APP names once or more, waits until the whole UI shows, which is after the splash closed, sends real input
# and judges what the system reports: the window's state and the controls that the accessibility interface lists.
class DesktopTestCase(unittest.TestCase):
    # Builds the target, whose app starts with two game files that the user chose before.
    def setUp(self) -> None:
        keep_game_files()
        self.clock = Clock()
        self.system = this_system(self.clock)
        self.addCleanup(self.system.close)
        self.target = self.new_target()

    # A driver for one more start of the app, which saves the state of the app when a test fails.
    def new_target(self) -> DesktopTarget:
        return replace(self.system.new_target(desktop_executable()), save_state=save_app_state)

    # A session of the test on the target that prints its evidence to the output. It begins once the app is in the
    # foreground, or once start returned when the test gives its own way to start the app.
    def session(self, start: Callable[[], None] | None = None) -> Session:
        return Session(self.id(), self.target, self.clock, sys.stdout, start)

    # Removes the folder, now and after the test.
    def remove_folder(self, folder: Path) -> None:
        shutil.rmtree(folder, ignore_errors=True)
        self.addCleanup(shutil.rmtree, folder, ignore_errors=True)

    # Removes the app's .NET program with its folder as soon as no process uses it.
    def remove_program(self) -> None:
        wait_until(self.clock, "remove the program", "a program that no process uses",
            lambda: self.remove_folder(program_folder()) or program_folder().exists(), lambda exists: not exists,
            WAIT_SECONDS)

    # The steps of the shared cases in the session with the supplies, once the whole UI shows.
    def shared_steps(self, session: Session, supplies: Supplies = Supplies()) -> CaseContext:
        self.wait_for_ui(session)
        return CaseContext(session, self.system.traits.profile, supplies)

    # What the app wrote to its output.
    def output(self) -> str:
        return "".join(self.target.app.logs().values())

    # Waits until the app wrote the line that starts with the text to its output.
    def wait_for_output(self, session: Session, step: str, start: str, limit_seconds: float) -> None:
        session.waits.wait_until(step, f"the line {start!r} in the app's output", self.output,
            lambda output: start in output, limit_seconds)

    # Waits until the app wrote that its whole UI shows, on whichever page it opened.
    def wait_for_shown(self, session: Session) -> None:
        self.wait_for_output(session, "show the UI", UI_SHOWN, START_SECONDS)

    # Waits until the app wrote that its whole UI shows and the accessibility interface lists its search box, which
    # WebKit does only after the first read, and returns the window's state then.
    def wait_for_ui(self, session: Session) -> WindowState:
        self.wait_for_shown(session)
        started = self.clock.now()
        self.wait_for_search_box(session, "find the search box", "without text", lambda box: box.value == "")
        print(f"The driver found the search box {self.clock.now() - started:.2f} s after the UI showed.")
        return session.read_window()

    # Waits until the app wrote that its .NET program answered, and prints how long that took.
    def wait_for_answer(self, session: Session, step: str, limit_seconds: float) -> None:
        started = self.clock.now()
        self.wait_for_output(session, step, APP_ANSWERED, limit_seconds)
        print(f"The .NET program answered after {self.clock.now() - started:.2f} s: {step}.")

    # Waits until the started app shows its whole UI and its .NET program answered in the step.
    def wait_for_start(self, session: Session, step: str, limit_seconds: float) -> None:
        self.wait_for_ui(session)
        self.wait_for_answer(session, step, limit_seconds)

    # Starts the app, waits until its .NET program answered in the step and ends the app.
    def check_start(self, step: str, limit_seconds: float) -> None:
        with self.session() as session:
            self.wait_for_start(session, step, limit_seconds)

    # Waits until the window holds exactly one text box that accept takes, and returns it.
    def wait_for_search_box(self, session: Session, step: str, expected: str,
        accept: Callable[[Control], bool]) -> Control:
        return session.waits.wait_until(step, f"one text box {expected}", lambda: controls(session, Role.TEXT_BOX),
            lambda boxes: len(boxes) == 1 and accept(boxes[0]), WAIT_SECONDS)[0]

    # Clicks the search box and waits until it has the keys.
    def click_search_box(self, session: Session) -> None:
        box, = controls(session, Role.TEXT_BOX)
        session.actions.click(box.bounds.center)
        self.wait_for_search_box(session, "click the search box", "with the keys", lambda box: box.focused)

    # The number of tabs in the tab strip.
    def tab_count(self, session: Session) -> int:
        return len(Locators(session.read_controls()).strip().tabs)

    # Waits until the tab strip has as many tabs.
    def wait_for_tab_count(self, session: Session, step: str, expected: int) -> None:
        session.waits.wait_until(step, f"{expected} tabs", lambda: self.tab_count(session),
            lambda count: count == expected, WAIT_SECONDS)

    # Presses the shortcut for a new tab and waits until the strip has one more.
    def add_tab(self, session: Session) -> None:
        self.add_tabs(session, 1)

    # Presses the shortcut for a new tab as often as told, and waits until the strip has as many more.
    def add_tabs(self, session: Session, count: int) -> None:
        before = self.tab_count(session)

        for _ in range(count):
            session.actions.press_keys(self.system.traits.modifier, "t")

        self.wait_for_tab_count(session, "press the shortcut for a new tab", before + count)

    # The language button and the settings button at the end of the first row in a page that is drawn at the scale. The
    # row is read from no tab, because the first row of a narrow window holds none at a large scale.
    def strip_end(self, session: Session, scale: float = 1) -> tuple[Control, Control]:
        first_row = replace(session.read_window().bounds, height=ROW_HEIGHT * scale)
        return Locators(session.read_controls()).strip_end(first_row)

    # Presses each letter in turn with the modifier of the system held.
    def press_with_modifier(self, session: Session, *letters: str) -> None:
        for letter in letters:
            session.actions.press_keys(self.system.traits.modifier, letter)

    # Waits until as many messages show as titles are given, with those titles and the other texts. Where the system
    # lists no text of a message, only the number of the buttons that close one tells of them.
    def wait_for_messages(self, session: Session, step: str, titles: tuple[str, ...], *texts: str) -> None:
        listed = (*titles, *texts) if self.system.traits.lists_messages else ()
        session.waits.wait_until(step, f"{len(titles)} messages with {(*titles, *texts)}",
            lambda: other_texts(session.read_controls()),
            lambda names: names.count(CLOSE_MESSAGE) == len(titles) and holds_each(names, listed), START_SECONDS)

    # Closes each message, because messages can cover the buttons of Setup.
    def close_messages(self, session: Session) -> None:
        while messages := Locators(session.read_controls()).named(CLOSE_MESSAGE):
            session.actions.click(messages[0].bounds.center)
            session.waits.wait_until("close a message", f"fewer than {len(messages)} messages",
                lambda: len(Locators(session.read_controls()).named(CLOSE_MESSAGE)),
                lambda count: count < len(messages), WAIT_SECONDS)

    # Clicks the settings button, which shows the Settings page, with Setup as its first category.
    def open_settings_page(self, session: Session) -> None:
        _, settings = self.strip_end(session)
        session.actions.click(settings.bounds.center)

    # Waits until Setup says each of the texts about the game files.
    def wait_for_setup(self, session: Session, step: str, limit_seconds: float, *texts: str) -> None:
        session.waits.wait_until(step, f"{texts} on Setup", lambda: setup_texts(session.read_controls()),
            lambda names: holds_each(names, texts), limit_seconds)

    # Types the path in the place of the one in the box of the game file on Setup, and presses Enter.
    def enter_path(self, session: Session, name: str, path: str) -> None:
        self.write_path(session, name, path)
        session.actions.press_keys(Key.ENTER)

    # Types the path in the place of the one in the box of the game file on Setup.
    def write_path(self, session: Session, name: str, path: str) -> None:
        self.mark_text(session, name)
        session.actions.type_text(path)

    # Clicks the text box of the name and marks its whole text.
    def mark_text(self, session: Session, name: str) -> None:
        session.actions.click(Locators(session.read_controls()).text_box(name).bounds.center)
        session.waits.wait_until(f"click the text box {name!r}", "the box with the keys",
            lambda: Locators(session.read_controls()).text_box(name).focused, bool, WAIT_SECONDS)
        self.press_with_modifier(session, MARK_ALL)
