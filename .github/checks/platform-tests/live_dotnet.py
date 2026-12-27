# Live tests of the .NET that the published desktop app needs: its installation, its update and a damaged one.
# live_desktop.py runs them.
import os
import sys
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from unittest import mock

from desktop.desktop_test_case import DesktopTestCase
from desktop.dotnet_archive import DOTNET_ARCHIVE, unpack_archive
from desktop.dotnet_program import PROGRAM_ENDED
from desktop.held_proxy import HeldProxy
from desktop.install_answers import InstallAnswers
from desktop.limits import START_SECONDS, WAIT_SECONDS
from desktop.system_traits import EMPTIED_LIBRARY
from desktop.window_steps import controls
from driver.app_data import DOTNET_VERSION, dotnet_folder, settings_path
from driver.control import Control
from driver.phases import APP_ANSWERED
from driver.role import Role
from driver.session import Session
from driver.synchronizer import wait_until
from driver.systems import LINUX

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
DOWNLOAD_PAGE = f"https://dotnet.microsoft.com/download/dotnet/{DOTNET_VERSION}"

INSTALL_SECONDS = 180

# The part of the time in which the app unpacks .NET that its longest answer has to stay below in one installation of a
# test. In trials on Linux and Windows, idle and busy, the lowest part of a test was at most 0.22, and at least 0.65 in
# an app whose page unpacks .NET itself.
LONGEST_ANSWER = 0.5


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

    # The buttons with the name.
    def named_buttons(self, session: Session, name: str) -> list[Control]:
        return [button for button in controls(session, Role.BUTTON) if button.name == name]

    # Clicks the button that opens Microsoft's page. A program in the place of xdg-open, which opens pages on Linux,
    # writes down the address that it gets.
    def check_download_page(self, session: Session, opened: Path) -> None:
        button, = self.named_buttons(session, OPEN_PAGE)
        session.actions.click(button.bounds.center)
        session.waits.wait_until("click the button for the download page", f"the opened address {DOWNLOAD_PAGE}",
            lambda: opened.read_text() if opened.exists() else "", lambda address: address.strip() == DOWNLOAD_PAGE,
            WAIT_SECONDS)

    # Puts the program in the place of xdg-open into the folder, and returns the environment that finds it there.
    def recorder(self, folder: Path) -> dict[str, str]:
        program = folder / "xdg-open"
        program.write_text(f"#!/bin/sh\necho \"$1\" > '{folder}/opened'\n")
        program.chmod(0o755)
        return {"PATH": f"{folder}{os.pathsep}{os.environ['PATH']}"}

    # Without .NET and the internet, the app offers another try and Microsoft's page, and its UI works. Once the user
    # installed .NET by hand, another try takes it without a new start, and the app installs none. Only Linux lets the
    # test see which page the app opens. The error log says once why the installation failed, although no .NET program
    # runs.
    def test_a_failed_installation_offers_dotnet_by_hand(self) -> None:
        self.remove_folder(dotnet_folder())

        with (tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as dotnet,
            tempfile.TemporaryDirectory() as programs):
            environment = {DOTNET_ROOT: dotnet, **OFFLINE, **self.recorder(Path(programs))}

            with mock.patch.dict(os.environ, environment), self.session() as session:
                session.waits.expect_error(NOT_INSTALLED)
                self.wait_for_ui(session)
                session.waits.wait_until("start without .NET and the internet", f"a button {TRY_AGAIN!r}",
                    lambda: self.named_buttons(session, TRY_AGAIN), lambda buttons: len(buttons) == 1, START_SECONDS)

                if sys.platform == LINUX:
                    self.check_download_page(session, Path(programs, "opened"))

                self.assertNotIn(APP_ANSWERED, self.output())

                with mock.patch.dict(os.environ):
                    del os.environ[PROXY]
                    self.unpack_dotnet(Path(dotnet))

                button, = self.named_buttons(session, TRY_AGAIN)
                session.actions.click(button.bounds.center)
                self.wait_for_answer(session, "try again with a .NET installed by hand", WAIT_SECONDS)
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

    # Starts the app, which installs .NET in the step, in the place of the damaged one when it has one in that folder.
    # The error log then says once what is wrong. Returns the part of the time in which the app unpacked .NET that its
    # longest answer to a key took.
    def install(self, step: str, damaged: Path | None = None) -> float:
        with HeldProxy(self.clock.now) as proxy, mock.patch.dict(os.environ, {PROXY: proxy.address}):
            with self.session() as session:
                for error in () if damaged is None else (DAMAGED, PROGRAM_ENDED):
                    session.waits.expect_error(error)

                answers = InstallAnswers(self.shared_steps(session), proxy, settings_path(), self.clock)
                longest = answers.measure(INSTALL_SECONDS)
                self.wait_for_answer(session, step, INSTALL_SECONDS)

                if damaged is not None:
                    self.wait_for_removal(session, "remove the damaged .NET", damaged)

                return longest

    # Damages the library of the one .NET that the app installed, and checks that the next start installs a new one,
    # runs on it and removes the damaged one. Returns what install does.
    def check_new_dotnet_after_damage(self, library: str) -> float:
        damaged, = self.installed_folders()
        wait_until(self.clock, f"damage {library}", "a library that no process uses",
            lambda: self.damage(damaged, library), bool, WAIT_SECONDS)

        return self.install(f"start with a damaged {library}", damaged)

    # A start without .NET installs it, and a later start uses that .NET without the internet. The error log then says
    # why the look for a newer patch failed, since the computer still has a network. A start with a damaged one installs
    # a new one. The app answers keys while it installs. A busy computer can hold up one answer in any app, so it is
    # enough that one of the installations had only quick ones.
    def test_an_installed_dotnet_serves_later_starts_until_it_is_damaged(self) -> None:
        self.remove_folder(dotnet_folder())
        self.remove_folder(settings_path().parent)

        with self.hidden_dotnet():
            longest = [self.install("install .NET")]

            (dotnet_folder() / DOTNET_VERSION / LAST_LOOK).unlink(missing_ok=True)

            with mock.patch.dict(os.environ, OFFLINE), self.session() as session:
                session.waits.expect_error(NOT_INSTALLED)
                self.wait_for_start(session, "start without the internet", WAIT_SECONDS)
                session.waits.wait_for_expected_errors("look for a newer patch", WAIT_SECONDS)

            for library in self.system.traits.damaged_libraries:
                longest.append(self.check_new_dotnet_after_damage(library))

        self.assertLess(min(longest), LONGEST_ANSWER, "The app answered no key while it unpacked .NET.")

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
