# Live tests of the .NET that the published desktop app needs: its installation, its update and a damaged one.
# live_desktop.py runs them.
import os
import sys
import tempfile
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path
from unittest import mock

from cases.geometry import bottom
from cases.window_cases import TOLERANCE
from desktop.desktop_test_case import DesktopTestCase
from desktop.dotnet_archive import DOTNET_ARCHIVE, unpack_archive
from desktop.dotnet_program import PROGRAM_ENDED
from desktop.limits import START_SECONDS, WAIT_SECONDS
from desktop.setup_texts import CLOSE_MESSAGE, READY, WAITING
from desktop.system_traits import EMPTIED_LIBRARY
from driver.app_data import DOTNET_VERSION, dotnet_folder
from driver.control import Control
from driver.key import Key
from driver.phases import APP_ANSWERED
from driver.rectangle import Rectangle
from driver.role import Role
from driver.session import Session
from driver.synchronizer import wait_until
from driver.systems import LINUX
from made_up_game_files import GAME_VERSION

# The environment variable that names the one folder in which the launcher of the .NET program looks for .NET.
DOTNET_ROOT = "DOTNET_ROOT"

# An environment in which each request of the app for the internet fails at once: nothing listens on the port 9.
PROXY = "HTTPS_PROXY"
OFFLINE = {PROXY: "http://127.0.0.1:9"}

# An older patch of the version of .NET that the app needs.
OLDER_PATCH = f"{DOTNET_VERSION}.0"

# The file that marks a .NET that the app installed completely.
INSTALLED_MARK = "complete.txt"

# The file that an app writes when it looked for a newer patch. The next look comes a day later.
LAST_LOOK = "last-look.txt"

# What the error log says when an installation or an update failed without the internet, and about a damaged .NET that
# the app installed.
NOT_INSTALLED = ".NET could not be installed (NoConnection)"
DAMAGED = " is damaged: "

TRY_AGAIN = "Try again"
OPEN_PAGE = "Open download page"

# The name of the section about .NET on Setup, the first category of the Settings page.
SETUP_SECTION = ".NET"

# The number of buttons of the toast about a failed installation: its two ways out and its X.
TOAST_BUTTONS = 3

# More presses than lead from the start of the Settings page to any control of Setup.
MOST_PRESSES = 40

DOWNLOAD_PAGE = f"https://dotnet.microsoft.com/download/dotnet/{DOTNET_VERSION}"

INSTALL_SECONDS = 180


# The .NET of the app.
class DotnetTests(DesktopTestCase):
    # Unpacks the .NET of OLDER_PATCH into the folder, as a user can who installs it by hand.
    def unpack_dotnet(self, folder: Path) -> None:
        unpack_archive(DOTNET_ARCHIVE.format(OLDER_PATCH, self.system.traits.dotnet_archive), folder)

    # Puts a .NET of an older patch where the app keeps those that it installed, and returns its folder.
    def install_older_dotnet(self) -> Path:
        folder = dotnet_folder() / DOTNET_VERSION / "older"
        self.unpack_dotnet(folder)
        (folder / INSTALLED_MARK).touch()
        return folder

    # The folders that hold a complete .NET that the app installed.
    def installed_folders(self) -> list[Path]:
        return [mark.parent for mark in dotnet_folder().glob(f"*/*/{INSTALLED_MARK}")]

    # Hides the .NET of the computer from the apps that start in the block, which find an empty folder in its place.
    @contextmanager
    def hidden_dotnet(self) -> Iterator[None]:
        with tempfile.TemporaryDirectory() as empty, mock.patch.dict(os.environ, {DOTNET_ROOT: empty}):
            yield

    # Waits until the app removed the folder with a .NET that it installed, and requires that one other is left.
    def wait_for_removal(self, session: Session, step: str, folder: Path) -> None:
        session.waits.wait_until(step, f"no folder {folder}", folder.exists, lambda exists: not exists, WAIT_SECONDS)
        self.assertEqual(1, len(self.installed_folders()))

    # Waits until the button for another try shows or no longer shows in the place that find reads.
    def wait_for_try_again(self, session: Session, step: str, place: str, find: Callable[[Control], list[Control]],
        shows: bool, limit_seconds: float) -> None:
        session.waits.wait_until(step, f"{'a' if shows else 'no'} button {TRY_AGAIN!r} {place}",
            lambda: _named(find(session.read_controls()), TRY_AGAIN), lambda buttons: len(buttons) == int(shows),
            limit_seconds)

    # Waits until the toast has one button of the name, and clicks it.
    def click_in_toast(self, session: Session, name: str) -> None:
        button, = session.waits.wait_until(f"look for {name!r} in the toast", f"a button {name!r} in the toast",
            lambda: _named(_toast_buttons(session.read_controls()), name), lambda buttons: len(buttons) == 1,
            WAIT_SECONDS)
        session.actions.click(button.bounds.center)

    # The button for another try on Setup, or None while Setup has none.
    def setup_button(self, session: Session) -> Control | None:
        return next(iter(_named(_setup_buttons(session.read_controls()), TRY_AGAIN)), None)

    # What has the focus, and the place of each button for another try on Setup, which a failed step names.
    def focus_on_setup(self, session: Session) -> tuple[list[tuple[Role, str, Rectangle]], list[Rectangle]]:
        root = session.read_controls()
        return _focus(root), [button.bounds for button in _named(_setup_buttons(root), TRY_AGAIN)]

    # Presses the Tab key, and waits until another control has the focus. The key alone reaches the buttons on macOS
    # too, while Option and Tab pass over them there.
    def go_to_next_control(self, session: Session) -> None:
        before, _ = self.focus_on_setup(session)
        session.actions.press_keys(Key.TAB)
        session.waits.wait_until(f"press Tab on the way to {TRY_AGAIN!r}",
            f"the focus on another control, listed before the place of {TRY_AGAIN!r}",
            lambda: self.focus_on_setup(session), lambda found: found[0] not in ([], before), WAIT_SECONDS)

    # Goes from control to control with the Tab key until the button for another try on Setup has the focus, for which
    # the app scrolls to it. Returns the button once it lies in the window in its whole height, because a system can
    # report a control beyond the edge as lower than it is.
    def scroll_to_try_again(self, session: Session, height: float) -> Control:
        for _ in range(MOST_PRESSES):
            button = self.setup_button(session)

            if button is not None and button.focused:
                break

            self.go_to_next_control(session)

        window = session.read_window().bounds
        return session.waits.wait_until(f"go to {TRY_AGAIN!r} on Setup",
            f"the button with the focus, {height} high inside {window}", lambda: self.setup_button(session),
            lambda button: button is not None and button.focused
                and abs(button.bounds.height - height) <= TOLERANCE
                and window.top <= button.bounds.top and bottom(button.bounds) <= bottom(window), WAIT_SECONDS)

    # Clicks the button of the toast that opens Microsoft's page. A program in the place of xdg-open, which opens pages
    # on Linux, writes down the address that it gets.
    def check_download_page(self, session: Session, opened: Path) -> None:
        self.click_in_toast(session, OPEN_PAGE)
        session.waits.wait_until("click the button for the download page", f"the opened address {DOWNLOAD_PAGE}",
            lambda: opened.read_text() if opened.exists() else "", lambda address: address.strip() == DOWNLOAD_PAGE,
            WAIT_SECONDS)

    # Puts the program in the place of xdg-open into the folder, and returns the environment that finds it there.
    def recorder(self, folder: Path) -> dict[str, str]:
        program = folder / "xdg-open"
        program.write_text(f"#!/bin/sh\necho \"$1\" > '{folder}/opened'\n")
        program.chmod(0o755)
        return {"PATH": f"{folder}{os.pathsep}{os.environ['PATH']}"}

    # Closes the toast about the failed installation with its X, opens Setup, which says that the game files wait for
    # .NET, and tries again there. The button on Setup is as high as the one of the toast and can lie below the edge of
    # the window.
    def try_again_on_setup(self, session: Session) -> None:
        in_toast, = _named(_toast_buttons(session.read_controls()), TRY_AGAIN)
        self.click_in_toast(session, CLOSE_MESSAGE)
        self.wait_for_try_again(session, "click the X of the toast", "in a toast", _toast_buttons, False, WAIT_SECONDS)
        self.open_setup(session)
        self.wait_for_try_again(session, "open Setup", "on Setup", _setup_buttons, True, WAIT_SECONDS)
        self.wait_for_setup(session, "open Setup", WAIT_SECONDS, WAITING)
        button = self.scroll_to_try_again(session, in_toast.bounds.height)
        session.actions.click(button.bounds.center)

    # Without .NET and the internet, the app offers another try and Microsoft's page in a toast, and its UI works. Once
    # the user closed the toast and installed .NET by hand, another try on Setup takes it without a new start, the app
    # installs none, Setup offers no more tries, and the app loads the game files by itself. Only Linux lets the test
    # see which page the app opens. The error log says once why the installation failed, although no .NET program runs.
    def test_a_failed_installation_offers_dotnet_by_hand(self) -> None:
        self.remove_folder(dotnet_folder())

        with (tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as dotnet,
            tempfile.TemporaryDirectory() as programs):
            environment = {DOTNET_ROOT: dotnet, **OFFLINE, **self.recorder(Path(programs))}

            with mock.patch.dict(os.environ, environment), self.session() as session:
                session.waits.expect_error(NOT_INSTALLED)
                self.wait_for_ui(session)
                self.wait_for_try_again(session, "start without .NET and the internet", "in a toast", _toast_buttons,
                    True, START_SECONDS)

                if sys.platform == LINUX:
                    self.check_download_page(session, Path(programs, "opened"))

                self.assertNotIn(APP_ANSWERED, self.output())

                with mock.patch.dict(os.environ):
                    del os.environ[PROXY]
                    self.unpack_dotnet(Path(dotnet))

                self.try_again_on_setup(session)
                self.wait_for_answer(session, "try again with a .NET installed by hand", WAIT_SECONDS)
                self.wait_for_try_again(session, "run on the .NET installed by hand", "on Setup", _setup_buttons, False,
                    WAIT_SECONDS)
                self.wait_for_setup(session, "run on the .NET installed by hand", WAIT_SECONDS,
                    READY.format(GAME_VERSION))
                self.assertFalse(dotnet_folder().exists())

    # Whether the library of the .NET in the folder is damaged now: gone, or empty for EMPTIED_LIBRARY. Windows keeps a
    # library while a process uses it, as one of an app does for a moment after the app ended.
    def damage(self, folder: Path, library: str) -> bool:
        path, = folder.glob(f"shared/*/*/{library}")

        try:
            path.unlink()
        except PermissionError:
            return False

        if library == EMPTIED_LIBRARY:
            path.touch()

        return True

    # Damages the library of the one .NET that the app installed, and checks that the next start installs a new one,
    # runs on it, removes the damaged one and says so once in the error log.
    def check_new_dotnet_after_damage(self, library: str) -> None:
        damaged, = self.installed_folders()
        wait_until(self.clock, f"damage {library}", "a library that no process uses",
            lambda: self.damage(damaged, library), bool, WAIT_SECONDS)

        with self.session() as session:
            session.waits.expect_error(DAMAGED)
            session.waits.expect_error(PROGRAM_ENDED)
            self.wait_for_start(session, f"start with a damaged {library}", INSTALL_SECONDS)
            self.wait_for_removal(session, "remove the damaged .NET", damaged)

    # A start without .NET installs it, and a later start uses that .NET without the internet. The error log then says
    # why the look for a newer patch failed, since the computer still has a network. A start with a damaged one installs
    # a new one.
    def test_an_installed_dotnet_serves_later_starts_until_it_is_damaged(self) -> None:
        self.remove_folder(dotnet_folder())

        with self.hidden_dotnet():
            self.check_start("install .NET", INSTALL_SECONDS)

            (dotnet_folder() / DOTNET_VERSION / LAST_LOOK).unlink(missing_ok=True)

            with mock.patch.dict(os.environ, OFFLINE), self.session() as session:
                session.waits.expect_error(NOT_INSTALLED)
                self.wait_for_start(session, "start without the internet", WAIT_SECONDS)
                session.waits.wait_for_expected_errors("look for a newer patch", WAIT_SECONDS)

            for library in self.system.traits.damaged_libraries:
                self.check_new_dotnet_after_damage(library)

    # An app that runs on a .NET of an older patch that it installed puts the newest one beside it and leaves its own in
    # place. The next start runs on the newest one and removes the older one.
    def test_a_start_updates_the_dotnet_of_the_app(self) -> None:
        self.remove_folder(dotnet_folder())
        older = self.install_older_dotnet()

        with self.hidden_dotnet():
            with self.session() as session:
                self.wait_for_start(session, "start with the older patch", WAIT_SECONDS)
                folders = session.waits.wait_until("update .NET", "a second complete .NET", self.installed_folders,
                    lambda found: len(found) > 1, INSTALL_SECONDS)
                self.assertIn(older, folders)

            with self.session() as session:
                self.wait_for_start(session, "start with the newest patch", WAIT_SECONDS)
                self.wait_for_removal(session, "remove the older patch", older)


# The buttons that the control holds, in their order.
def _buttons(control: Control) -> list[Control]:
    return [held for held in control.walk() if held.role is Role.BUTTON]


# The buttons of the name among the buttons.
def _named(buttons: list[Control], name: str) -> list[Control]:
    return [button for button in buttons if button.name == name]


# The buttons of the section about .NET on Setup in the window, none while the section does not show.
def _setup_buttons(root: Control) -> list[Control]:
    return [button for control in root.walk() if control.name == SETUP_SECTION for button in _buttons(control)]


# The role, the name and the place of each control with the focus.
def _focus(root: Control) -> list[tuple[Role, str, Rectangle]]:
    return [(control.role, control.name, control.bounds) for control in root.walk() if control.focused]


# The buttons of the toast about the failed installation in the window, of which the one for another try is the first,
# none while that toast does not show.
def _toast_buttons(root: Control) -> list[Control]:
    on_setup = _setup_buttons(root)
    others = [button for button in _buttons(root) if all(button is not held for held in on_setup)]
    names = [button.name for button in others]

    if TRY_AGAIN not in names:
        return []

    start = names.index(TRY_AGAIN)
    return others[start:start + TOAST_BUTTONS]
