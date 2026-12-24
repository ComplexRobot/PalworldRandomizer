# Live tests of the .NET that the published desktop app needs: its installation, its update and a damaged one.
# live_desktop.py runs them.
import os
import shutil
import sys
import tarfile
import tempfile
import urllib.request
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from unittest import mock

from desktop.desktop_test_case import DesktopTestCase
from desktop.dotnet_program import PROGRAM_ENDED
from desktop.limits import START_SECONDS, WAIT_SECONDS
from desktop.system_traits import EMPTIED_LIBRARY
from desktop.window_steps import controls
from driver.app_data import DOTNET_VERSION, dotnet_folder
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

# The archive of a version of .NET for a system, and an older patch of the version that the app needs.
DOTNET_ARCHIVE = "https://builds.dotnet.microsoft.com/dotnet/Runtime/{0}/dotnet-runtime-{0}-{1}.tar.gz"
OLDER_PATCH = f"{DOTNET_VERSION}.0"

# The file that marks a .NET that the app installed completely.
INSTALLED_MARK = "complete.txt"

# What the error log says when the installation failed without the internet, and about a damaged .NET that the app
# installed. A launcher that cannot use a .NET is no end of the program.
NOT_INSTALLED = ".NET could not be installed (NoConnection)"
DAMAGED = " is damaged."

TRY_AGAIN = "Try again"
OPEN_PAGE = "Open download page"
DOWNLOAD_PAGE = f"https://dotnet.microsoft.com/download/dotnet/{DOTNET_VERSION}"

INSTALL_SECONDS = 180


# The .NET of the app.
class DotnetTests(DesktopTestCase):
    # Unpacks the .NET of OLDER_PATCH into the folder, as a user can who installs it by hand.
    def unpack_dotnet(self, folder: Path) -> None:
        address = DOTNET_ARCHIVE.format(OLDER_PATCH, self.system.traits.dotnet_archive)

        with urllib.request.urlopen(address) as answer, tarfile.open(fileobj=answer, mode="r|gz") as archive:
            archive.extractall(folder, filter="data")

    # Puts a .NET of an older patch where the app keeps those that it installed, and returns its folder.
    def install_older_dotnet(self) -> Path:
        folder = dotnet_folder() / DOTNET_VERSION / "older"
        self.unpack_dotnet(folder)
        (folder / INSTALLED_MARK).touch()
        return folder

    # The folders that hold a complete .NET that the app installed.
    def installed_folders(self) -> list[Path]:
        return [mark.parent for mark in dotnet_folder().glob(f"*/*/{INSTALLED_MARK}")]

    # Removes each .NET that the app installed, now and after the test.
    def remove_installed_dotnet(self) -> None:
        shutil.rmtree(dotnet_folder(), ignore_errors=True)
        self.addCleanup(shutil.rmtree, dotnet_folder(), ignore_errors=True)

    # Hides the .NET of the computer from the apps that start in the block, which find an empty folder in its place.
    @contextmanager
    def hidden_dotnet(self) -> Iterator[None]:
        with tempfile.TemporaryDirectory() as empty, mock.patch.dict(os.environ, {DOTNET_ROOT: empty}):
            yield

    # Waits until the app wrote that its .NET program answered, and prints how long that took.
    def wait_for_answer(self, session: Session, step: str, limit_seconds: float) -> None:
        started = self.clock.now()
        self.wait_for_output(session, step, APP_ANSWERED, limit_seconds)
        print(f"The .NET program answered after {self.clock.now() - started:.2f} s: {step}.")

    # Starts the app, waits until its .NET program answered in the step and ends the app.
    def check_start(self, step: str, limit_seconds: float) -> None:
        with self.session() as session:
            self.wait_for_ui(session)
            self.wait_for_answer(session, step, limit_seconds)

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
        self.remove_installed_dotnet()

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

    # Damages the library of the one .NET that the app installed, and checks that the next start installs a new one,
    # runs on it, removes the damaged one and says so once in the error log.
    def check_new_dotnet_after_damage(self, library: str) -> None:
        damaged, = self.installed_folders()
        wait_until(self.clock, f"damage {library}", "a library that no process uses",
            lambda: self.damage(damaged, library), bool, WAIT_SECONDS)

        with self.session() as session:
            session.waits.expect_error(DAMAGED)

            if library == EMPTIED_LIBRARY:
                session.waits.expect_error(PROGRAM_ENDED)

            self.wait_for_ui(session)
            self.wait_for_answer(session, f"start with a damaged {library}", INSTALL_SECONDS)
            session.waits.wait_until("remove the damaged .NET", "no folder of it", damaged.exists,
                lambda exists: not exists, WAIT_SECONDS)
            self.assertEqual(1, len(self.installed_folders()))

    # A start without .NET installs it, and a later start uses that .NET without the internet. A start with a damaged
    # one installs a new one.
    def test_an_installed_dotnet_serves_later_starts_until_it_is_damaged(self) -> None:
        self.remove_installed_dotnet()

        with self.hidden_dotnet():
            self.check_start("install .NET", INSTALL_SECONDS)

            with mock.patch.dict(os.environ, OFFLINE):
                self.check_start("start without the internet", WAIT_SECONDS)

            for library in self.system.traits.damaged_libraries:
                self.check_new_dotnet_after_damage(library)

    # An app that runs on a .NET of an older patch that it installed puts the newest one beside it and leaves its own in
    # place. The next start runs on the newest one and removes the older one.
    def test_a_start_updates_the_dotnet_of_the_app(self) -> None:
        self.remove_installed_dotnet()
        older = self.install_older_dotnet()

        with self.hidden_dotnet():
            with self.session() as session:
                self.wait_for_ui(session)
                self.wait_for_answer(session, "start with the older patch", WAIT_SECONDS)
                folders = session.waits.wait_until("update .NET", "a second complete .NET", self.installed_folders,
                    lambda found: len(found) > 1, INSTALL_SECONDS)
                self.assertIn(older, folders)

            with self.session() as session:
                self.wait_for_ui(session)
                self.wait_for_answer(session, "start with the newest patch", WAIT_SECONDS)
                session.waits.wait_until("remove the older patch", "no folder of the older patch", older.exists,
                    lambda exists: not exists, WAIT_SECONDS)
                self.assertEqual(1, len(self.installed_folders()))
