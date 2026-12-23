# Live tests of the published desktop app through the platform driver of the system they run on. Each starts the app
# that DESKTOP_APP names, waits until its whole UI shows, which is after the splash closed, sends real input and judges
# what the system reports: the window's state and the controls that the accessibility interface lists. On Linux they
# need the session that linux_session.sh starts, on macOS the Accessibility permission.
import os
import shutil
import sys
import tarfile
import tempfile
import unittest
import urllib.request
from collections.abc import Callable
from pathlib import Path
from unittest import mock

from cases.locators import Locators
from cases.window_button import WindowButton
from driver.clock import Clock
from driver.control import Control
from driver.key import Key
from driver.point import Point
from driver.role import Role
from driver.session import Session
from driver.show_state import ShowState
from driver.target import Target
from driver.window_state import WindowState

WINDOWS = "win32"
MAC = "darwin"
TITLE = "Palworld Randomizer"
UI_SHOWN = "Phase UIShown "
DOTNET_FOLDER = "DOTNET_ROOT"
APP_ANSWERED = "Phase AppAnswered "
INSTALL_FOLDER = Path("com.complexrobot.palworld-randomizer", "DotNet")
INSTALLED_MARK = "complete.txt"
OLDER_DOTNET = "https://builds.dotnet.microsoft.com/dotnet/Runtime/11.0.0/dotnet-runtime-11.0.0-{0}.tar.gz"
DOTNET_SYSTEMS = {WINDOWS: "win-x64", MAC: "osx-arm64"}
TRY_AGAIN = "Try again"

# An environment in which each request of the app for the internet fails at once: nothing listens on the port 9.
OFFLINE = {"HTTPS_PROXY": "http://127.0.0.1:9"}
TYPED = "pal"

# The names of the buttons of the New Tab page in their order, a search, and the one page whose name holds it.
PAGES = ["Pal Spawn Randomizer Settings", "Pal Spawn Randomizer Generate", "Pal Spawn Editor", "Settings"]
SEARCH = "edit"
FOUND_PAGE = "Pal Spawn Editor"

START_SECONDS = 60
INSTALL_SECONDS = 180
WAIT_SECONDS = 10
REOPENED_SECONDS = 3
MODIFIER = Key.COMMAND if sys.platform == MAC else Key.CONTROL

# The distance of a drag in both directions, and the distance from an edge of the window at which one takes hold.
DRAG = 20
EDGE_INSET = 2


# The driver of the system for the executable.
def target_of(executable: Path, clock: Clock) -> Target:
    if sys.platform == WINDOWS:
        from windows.windows_app_process import WindowsAppProcess
        from windows.windows_target import windows_target
        return windows_target(WindowsAppProcess(executable, clock), clock)

    if sys.platform == MAC:
        from macos.mac_desktop import mac_desktop
        return mac_desktop(executable, clock).target

    from linux.linux_target import linux_target
    from linux.x_server import XServer
    return linux_target(XServer(), executable, clock)


# The folder in which the app keeps the .NET that it installed.
def install_folder() -> Path:
    if sys.platform == WINDOWS:
        return Path(os.environ["LOCALAPPDATA"]) / INSTALL_FOLDER

    if sys.platform == MAC:
        return Path.home() / "Library" / "Application Support" / INSTALL_FOLDER

    return Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share") / INSTALL_FOLDER


# Puts a .NET of an older patch where the app keeps those that it installed, and returns its folder.
def install_older_dotnet() -> Path:
    folder = install_folder() / "11.0" / "older"
    address = OLDER_DOTNET.format(DOTNET_SYSTEMS.get(sys.platform, "linux-x64"))

    with urllib.request.urlopen(address) as answer, tarfile.open(fileobj=answer, mode="r|gz") as archive:
        archive.extractall(folder, filter="data")

    (folder / INSTALLED_MARK).touch()
    return folder


# The folders that hold a complete .NET that the app installed.
def installed_folders() -> list[Path]:
    return [mark.parent for mark in install_folder().glob(f"*/*/{INSTALLED_MARK}")]


# The left, top, width and height of the window's place, rounded to whole points.
def place(window: WindowState) -> tuple[int, int, int, int]:
    bounds = window.bounds
    return round(bounds.left), round(bounds.top), round(bounds.width), round(bounds.height)


# The desktop app, started once for each test.
class DesktopTests(unittest.TestCase):
    # Builds the target.
    def setUp(self) -> None:
        self.clock = Clock()
        self.target = target_of(Path(os.environ["DESKTOP_APP"]).resolve(), self.clock)

    # A session of the test on the target that prints its evidence to the output.
    def session(self) -> Session:
        return Session(self.id(), self.target, self.clock, sys.stdout)

    # Waits until the app wrote that its whole UI shows and the accessibility interface lists its search box, which
    # WebKit does only after the first read, and returns the window's state then.
    def wait_for_ui(self, session: Session) -> WindowState:
        session.waits.wait_until("show the UI", f"the line {UI_SHOWN!r} in the app's output",
            lambda: "".join(self.target.app.logs().values()), lambda output: UI_SHOWN in output, START_SECONDS)
        started = self.clock.now()
        self.wait_for_search_box(session, "find the search box", "without text", lambda box: box.value == "")
        print(f"The driver found the search box {self.clock.now() - started:.2f} s after the UI showed.")
        return session.read_window()

    # Waits until accept takes the window's state, and returns it.
    def wait_for_window(self, session: Session, step: str, expected: str,
        accept: Callable[[WindowState], bool]) -> WindowState:
        return session.waits.wait_until(step, expected, session.read_window, accept, WAIT_SECONDS)

    # Waits until the window holds exactly one text box that accept takes, and returns it.
    def wait_for_search_box(self, session: Session, step: str, expected: str,
        accept: Callable[[Control], bool]) -> Control:
        return session.waits.wait_until(step, f"one text box {expected}", lambda: self.controls(session, Role.TEXT_BOX),
            lambda boxes: len(boxes) == 1 and accept(boxes[0]), WAIT_SECONDS)[0]

    # The window's controls with the role.
    def controls(self, session: Session, role: Role) -> list[Control]:
        return [control for control in session.read_controls().walk() if control.role is role]

    # The buttons of the New Tab page, in their order.
    def page_buttons(self, session: Session) -> list[Control]:
        return [button for button in self.controls(session, Role.BUTTON) if button.name in PAGES]

    # Waits until the New Tab page holds the buttons of these names alone, and returns the buttons.
    def wait_for_pages(self, session: Session, step: str, names: list[str]) -> list[Control]:
        return session.waits.wait_until(step, f"the page buttons {names}", lambda: self.page_buttons(session),
            lambda buttons: [button.name for button in buttons] == names, WAIT_SECONDS)

    # The number of tabs in the tab strip.
    def tab_count(self, session: Session) -> int:
        return len(Locators(session.read_controls()).strip().tabs)

    # The window button that the app draws, found by its accessible name.
    def window_button(self, session: Session, button: WindowButton) -> Control:
        return Locators(session.read_controls()).window_button(button)

    # The middle of the move area, which is as wide as a window button and lies beside the minimize button, on the side
    # away from the close button.
    def move_area(self, session: Session) -> Point:
        minimize = self.window_button(session, WindowButton.MINIMIZE).bounds.center
        maximize = self.window_button(session, WindowButton.MAXIMIZE).bounds.center
        return Point(2 * minimize.left - maximize.left, minimize.top)

    # Presses the left button at the point, moves the pointer DRAG points to the right and down by direction and
    # releases the button there.
    def drag(self, session: Session, start: Point, direction: int) -> None:
        session.actions.press(start)

        for step in range(1, 5):
            distance = direction * DRAG * step / 4
            session.actions.move(Point(start.left + distance, start.top + distance))
            self.clock.sleep(0.05)

        session.actions.release()

    # The started app shows one window with the app's title in the foreground, neither maximized nor minimized.
    def test_the_started_window_is_titled_and_in_the_foreground(self) -> None:
        with self.session() as session:
            window = self.wait_for_ui(session)
            self.assertEqual((TITLE, True, True, ShowState.NORMAL),
                (window.title, window.visible, window.foreground, window.show_state))

    # The search box is empty at first. A click gives it the keys, typed text reaches it with the caret after the text,
    # and Left moves the caret.
    def test_a_click_typed_text_and_keys_reach_the_search_box(self) -> None:
        with self.session() as session:
            self.wait_for_ui(session)
            box, = self.controls(session, Role.TEXT_BOX)
            session.actions.click(box.bounds.center)
            self.wait_for_search_box(session, "click the search box", "with the keys", lambda box: box.focused)
            session.actions.type_text(TYPED)
            self.wait_for_search_box(session, f"type {TYPED!r}", f"holding {TYPED!r} with the caret after it",
                lambda box: (box.value, box.caret) == (TYPED, len(TYPED)))
            session.actions.press_keys(Key.LEFT)
            self.wait_for_search_box(session, "press Left", "with the caret one character back",
                lambda box: (box.value, box.caret) == (TYPED, len(TYPED) - 1))

    # The New Tab page offers every page of the app. A search keeps the page whose name holds it, and a click on its
    # button opens the page in the same tab, in the place of the New Tab page.
    def test_a_page_opens_from_the_new_tab_page(self) -> None:
        with self.session() as session:
            self.wait_for_ui(session)
            self.wait_for_pages(session, "show the New Tab page", PAGES)
            box, = self.controls(session, Role.TEXT_BOX)
            session.actions.click(box.bounds.center)
            self.wait_for_search_box(session, "click the search box", "with the keys", lambda box: box.focused)
            session.actions.type_text(SEARCH)
            button, = self.wait_for_pages(session, f"type {SEARCH!r}", [FOUND_PAGE])
            session.actions.click(button.bounds.center)
            session.waits.wait_until("click the page button", f"one tab named {FOUND_PAGE!r}",
                lambda: [tab.name for tab in self.controls(session, Role.TAB)], lambda names: names == [FOUND_PAGE],
                WAIT_SECONDS)
            self.assertEqual([], self.controls(session, Role.TEXT_BOX))

    # The system's modifier with T adds a tab, and with W closes it.
    def test_the_shortcuts_add_and_close_a_tab(self) -> None:
        with self.session() as session:
            self.wait_for_ui(session)
            before = self.tab_count(session)
            session.actions.press_keys(MODIFIER, "t")
            session.waits.wait_until("press the shortcut for a new tab", f"{before + 1} tabs",
                lambda: self.tab_count(session), lambda count: count == before + 1, WAIT_SECONDS)
            session.actions.press_keys(MODIFIER, "w")
            session.waits.wait_until("press the shortcut to close a tab", f"{before} tabs",
                lambda: self.tab_count(session), lambda count: count == before, WAIT_SECONDS)

    # A click on the maximize button maximizes the window, and a second click restores its place and size.
    def test_the_maximize_button_maximizes_and_restores_the_window(self) -> None:
        with self.session() as session:
            before = self.wait_for_ui(session)
            session.actions.click(self.window_button(session, WindowButton.MAXIMIZE).bounds.center)
            maximized = self.wait_for_window(session, "click the maximize button", "a maximized window",
                lambda window: window.show_state is ShowState.MAXIMIZED)
            self.check_free_area(maximized)
            self.wait_for_layout(session)
            session.actions.click(self.window_button(session, WindowButton.MAXIMIZE).bounds.center)
            self.wait_for_window(session, "click the maximize button again", f"a normal window at {place(before)}",
                lambda window: window.show_state is ShowState.NORMAL and place(window) == place(before))

    # Waits until the page is laid out for the size of the window: the close button is at an upper corner.
    def wait_for_layout(self, session: Session) -> None:
        def side_distance() -> float:
            window = session.read_window().bounds
            button = self.window_button(session, WindowButton.CLOSE).bounds
            return button.left - window.left if sys.platform == MAC else \
                window.left + window.width - button.left - button.width

        session.waits.wait_until("lay out the page", "the close button at the side of the window", side_distance,
            lambda distance: distance == 0, WAIT_SECONDS)

    # On Windows, checks that the maximized window leaves the taskbar free.
    def check_free_area(self, window: WindowState) -> None:
        if sys.platform == WINDOWS:
            from windows import win32
            self.assertEqual(win32.work_area(), window.bounds)

    # A click on the minimize button minimizes the window and takes the keys from it.
    def test_the_minimize_button_minimizes_the_window(self) -> None:
        with self.session() as session:
            self.wait_for_ui(session)
            session.actions.click(self.window_button(session, WindowButton.MINIMIZE).bounds.center)
            self.wait_for_window(session, "click the minimize button", "a minimized window without the keys",
                lambda window: window.show_state is ShowState.MINIMIZED and not window.foreground)

    # A drag of the move area moves the window by the distance of the drag and keeps its size.
    def test_a_drag_of_the_move_area_moves_the_window(self) -> None:
        with self.session() as session:
            left, top, width, height = place(self.wait_for_ui(session))
            self.drag(session, self.move_area(session), 1)
            moved = (left + DRAG, top + DRAG, width, height)
            self.wait_for_window(session, "drag the move area", f"the window at {moved}",
                lambda window: place(window) == moved)

    # A drag of an edge resizes the window: of the top left corner, for which the page draws a handle, and on macOS,
    # where the system resizes a frameless window, of the right edge.
    def test_a_drag_of_an_edge_resizes_the_window(self) -> None:
        with self.session() as session:
            window = self.wait_for_ui(session)
            left, top, width, height = place(window)

            if sys.platform == MAC:
                edge = Point(left + width - EDGE_INSET, window.bounds.center.top)
                direction, resized = -1, (left, top, width - DRAG, height)
            else:
                edge = Point(left + EDGE_INSET, top + EDGE_INSET)
                direction, resized = 1, (left + DRAG, top + DRAG, width - DRAG, height - DRAG)

            self.drag(session, edge, direction)
            self.wait_for_window(session, "drag an edge", f"the window at {resized}",
                lambda window: place(window) == resized)

    # A click on the close button ends the app without an error.
    def test_the_close_button_ends_the_app(self) -> None:
        with self.session() as session:
            self.wait_for_ui(session)
            session.actions.click(self.window_button(session, WindowButton.CLOSE).bounds.center)
            session.expect_clean_exit("click the close button", WAIT_SECONDS)

    # The app opens again right after a close, and its page still answers once the web view of the closed app is gone.
    def test_the_app_opens_again_right_after_its_close(self) -> None:
        with self.session() as session:
            self.wait_for_ui(session)
            session.actions.click(self.window_button(session, WindowButton.CLOSE).bounds.center)
            session.expect_clean_exit("click the close button", WAIT_SECONDS)

        with self.session() as session:
            self.wait_for_ui(session)
            self.clock.sleep(REOPENED_SECONDS)
            box, = self.controls(session, Role.TEXT_BOX)
            session.actions.click(box.bounds.center)
            self.wait_for_search_box(session, "click the search box", "with the keys", lambda box: box.focused)

    # Waits until the app wrote that its .NET program answered, and prints how long that took.
    def wait_for_answer(self, session: Session, step: str, limit_seconds: float) -> None:
        started = self.clock.now()
        session.waits.wait_until(step, f"the line {APP_ANSWERED!r} in the app's output",
            lambda: "".join(self.target.app.logs().values()), lambda output: APP_ANSWERED in output, limit_seconds)
        print(f"The .NET program answered {self.clock.now() - started:.2f} s after the UI showed: {step}.")

    # Removes each .NET that the app installed, now and after the test.
    def remove_installed_dotnet(self) -> None:
        shutil.rmtree(install_folder(), ignore_errors=True)
        self.addCleanup(shutil.rmtree, install_folder(), ignore_errors=True)

    # Without .NET on the computer, the app says that the download failed and offers another try while its UI works. A
    # start with the internet installs .NET, and a later one uses that .NET without the internet. DOTNET_ROOT names the
    # one folder in which the launcher of the .NET program then looks for .NET, and it is empty.
    def test_a_start_without_dotnet_installs_it(self) -> None:
        self.remove_installed_dotnet()

        with tempfile.TemporaryDirectory() as empty, mock.patch.dict(os.environ, {DOTNET_FOLDER: empty}):
            with mock.patch.dict(os.environ, OFFLINE), self.session() as session:
                self.wait_for_ui(session)
                session.waits.wait_until("start without .NET and the internet", f"a button {TRY_AGAIN!r}",
                    lambda: [button.name for button in self.controls(session, Role.BUTTON)],
                    lambda names: TRY_AGAIN in names, START_SECONDS)
                self.assertNotIn(APP_ANSWERED, "".join(self.target.app.logs().values()))

            with self.session() as session:
                self.wait_for_ui(session)
                self.wait_for_answer(session, "install .NET", INSTALL_SECONDS)

            with mock.patch.dict(os.environ, OFFLINE), self.session() as session:
                self.wait_for_ui(session)
                self.wait_for_answer(session, "start without the internet", WAIT_SECONDS)

    # An app that runs on a .NET of an older patch that it installed puts the newest one beside it and leaves its own in
    # place. The next start runs on the newest one and removes the older one.
    def test_a_start_updates_the_dotnet_of_the_app(self) -> None:
        self.remove_installed_dotnet()
        older = install_older_dotnet()

        with tempfile.TemporaryDirectory() as empty, mock.patch.dict(os.environ, {DOTNET_FOLDER: empty}):
            with self.session() as session:
                self.wait_for_ui(session)
                self.wait_for_answer(session, "start with the older patch", WAIT_SECONDS)
                folders = session.waits.wait_until("update .NET", "a second complete .NET", installed_folders,
                    lambda found: len(found) > 1, INSTALL_SECONDS)
                self.assertIn(older, folders)

            with self.session() as session:
                self.wait_for_ui(session)
                self.wait_for_answer(session, "start with the newest patch", WAIT_SECONDS)
                session.waits.wait_until("remove the older patch", "no folder of the older patch", older.exists,
                    lambda exists: not exists, WAIT_SECONDS)
                self.assertEqual(1, len(installed_folders()))


if __name__ == "__main__":
    unittest.main(verbosity=2)
