# Live tests of how the published desktop app starts and ends: the place of its window on the screen, a window that is
# minimized during the splash, a display scale of 2 on Linux, the close button and, on macOS, Command+Q. live_desktop.py
# runs them.
import errno
import os
import sys
import unittest
from collections.abc import Callable
from contextlib import closing
from pathlib import Path
from unittest import mock

import psutil

from cases.window_button import WindowButton
from cases.window_cases import TOLERANCE
from desktop.app_processes import dotnet_programs, page_processes, started_processes
from desktop.limits import START_SECONDS, WAIT_SECONDS
from desktop.window_steps import Place, click_window_button, place, wait_for_place
from desktop.window_test_case import LEAST_SIZE, ROUNDING, WindowTestCase
from driver.app_data import APP_TITLE, app_data_folder
from driver.driver_error import DriverError
from driver.key import Key
from driver.phases import PAGE_ANSWERED, SPLASH_SHOWN, UI_SHOWN
from driver.session import Session
from driver.show_state import ShowState
from driver.step_failure import StepFailure
from driver.systems import LINUX, MAC, WINDOWS

REOPENED_SECONDS = 3

# The width and the height of the started window on a screen with room for them.
START_SIZE = (1000, 700)

# The property in which X holds the sizes that a window asks for, and the place of the least width and height in it.
SIZE_HINTS = "WM_NORMAL_HINTS"
LEAST_SIZE_HINTS = slice(5, 7)

# The starts of the app in which a test tries to minimize the window before the UI shows, and the seconds between two
# looks for the splash.
SPLASH_STARTS = 5
SPLASH_POLL_SECONDS = 0.01

# The environment variable from which GTK takes the scale of the display on X, and the scale of the test.
DISPLAY_SCALE = {"GDK_SCALE": "2"}

# The text of a file without settings, and the seconds for which a test holds the settings back from the page. WebKitGTK
# has drawn the few frames that a page outside of the window gets by then.
NO_SETTINGS = "{}"
HELD_SECONDS = 1
ENCODING = "utf-8"


# Opens the pipe for writing and returns its file descriptor, or None while no program reads the pipe.
def writing_end(pipe: Path) -> int | None:
    try:
        return os.open(pipe, os.O_WRONLY | os.O_NONBLOCK)
    except OSError as error:
        if error.errno != errno.ENXIO:
            raise

        return None


# The start and the end of the app.
class StartTests(WindowTestCase):
    # The place that the window had during the splash, before the test minimized it.
    splash_place: Place

    # Checks that the started window has its size at the scale, or as much of it as the free area of the screen has room
    # for, and lies in the middle of that area, and that its page fills it.
    def check_start_place(self, session: Session, scale: float = 1) -> None:
        window = self.wait_for_ui(session)
        area = self.system.free_area()
        width, height = min(START_SIZE[0] * scale, area.width), min(START_SIZE[1] * scale, area.height)
        expected = (area.center.left - width / 2, area.center.top - height / 2, width, height)

        for name, found, goal in zip(("left", "top", "width", "height"), place(window), expected, strict=True):
            self.assertAlmostEqual(goal, found, delta=TOLERANCE, msg=f"The {name} of {window.bounds} in {area}")

        self.wait_for_layout(session, 0 if scale == 1 else ROUNDING)

    # Whether the window of the app is minimized, after the system was asked for that once the splash shows. Notes the
    # place of the window before.
    def minimize(self) -> bool:
        if SPLASH_SHOWN not in self.output():
            return False

        window = self.target.window_reader.read_window()

        if window.show_state is ShowState.MINIMIZED:
            return True

        self.splash_place = place(window)
        self.target.app.minimize()
        return self.target.window_reader.read_window().show_state is ShowState.MINIMIZED

    # Minimizes the window of the launched app as soon as the splash shows. Fails when it is not minimized in time, with
    # the last reason that the system gave.
    def minimize_splash(self) -> None:
        limit = self.clock.now() + START_SECONDS
        reason: Exception | None = None

        while self.clock.now() < limit:
            try:
                if self.minimize():
                    return
            except (DriverError, StepFailure) as failure:
                reason = failure

            self.clock.sleep(SPLASH_POLL_SECONDS)

        raise DriverError(f"no splash could be minimized within {START_SECONDS} seconds: {reason}") from reason

    # Starts the app and minimizes its window while the splash shows. Starts it again when the UI showed first.
    def start_minimized(self) -> None:
        for _ in range(SPLASH_STARTS):
            self.target.app.launch()
            self.minimize_splash()

            if UI_SHOWN not in self.output():
                return

            self.target.app.stop()

        raise DriverError(f"the UI showed before the window was minimized in each of {SPLASH_STARTS} starts")

    # The started app shows one window with the app's title in the foreground, neither maximized nor minimized.
    def test_the_started_window_is_titled_and_in_the_foreground(self) -> None:
        with self.session() as session:
            window = self.wait_for_ui(session)
            self.assertEqual((APP_TITLE, True, True, ShowState.NORMAL),
                (window.title, window.visible, window.foreground, window.show_state))

    # The window has its full size in the middle of the free area of the screen, as far as that has room.
    @unittest.skipIf(sys.platform == MAC, "The test of the small free area does the same on the low screen of a Mac.")
    def test_the_started_window_lies_in_the_middle_of_the_free_area(self) -> None:
        with self.session() as session:
            self.check_start_place(session)

    # The window has its least size as soon as it shows, while its page still loads.
    @unittest.skipUnless(sys.platform == LINUX, "Only X tells another program the least size of a window.")
    def test_the_window_has_its_least_size_from_its_first_moment(self) -> None:
        from linux.app_windows import AppWindows
        from linux.x_server import XServer

        with closing(XServer()) as server, self.session(self.target.app.launch) as session:
            windows = AppWindows(server)
            process_id = self.target.app.process_id
            session.waits.wait_until("show the window", "one window of the app", lambda: windows.shows_one(process_id),
                bool, START_SECONDS)
            hints = server.values(SIZE_HINTS, windows.only_window(process_id))
            self.assertEqual(LEAST_SIZE, hints[LEAST_SIZE_HINTS])

    # On a screen that is too low for the window, the window fits into what the taskbar, the panel or the Dock leaves.
    def test_the_started_window_fits_a_small_free_area(self) -> None:
        scale = self.system.shrink_free_area(self.addCleanup)
        self.assertLess(self.system.free_area().height, START_SIZE[1] * scale)

        with self.session() as session:
            self.check_start_place(session, scale)

    # Puts a pipe in the place of the file with the settings of the app until the end of the test, and returns the pipe
    # and what the file held.
    def settings_pipe(self) -> tuple[Path, str]:
        settings = app_data_folder() / "Config" / "Setup.json"
        text = settings.read_text(ENCODING) if settings.exists() else NO_SETTINGS
        self.addCleanup(settings.write_text, text, ENCODING)
        settings.parent.mkdir(parents=True, exist_ok=True)
        settings.unlink(missing_ok=True)
        os.mkfifo(settings)
        self.addCleanup(settings.unlink)
        return settings, text

    # The UI also shows at a display scale of 2 when the page draws it late. GTK places the page at whole points, and
    # WebKitGTK draws only a few frames of a page that lies wholly outside of the window, where it waits for its UI.
    # Whether the UI came in time for these frames was up to chance, so the test holds back the settings, without which
    # the page draws no UI.
    @unittest.skipUnless(sys.platform == LINUX, "Only WebKitGTK stops drawing a page outside of the window.")
    def test_a_late_ui_shows_at_a_display_scale_of_2(self) -> None:
        pipe, text = self.settings_pipe()

        with mock.patch.dict(os.environ, DISPLAY_SCALE), self.session() as session:
            end = session.waits.wait_until("hold back the settings", "a page that reads its settings",
                lambda: writing_end(pipe), lambda end: end is not None, START_SECONDS)

            with os.fdopen(end, "w", encoding=ENCODING) as settings:
                self.clock.sleep(HELD_SECONDS)
                settings.write(text)

            self.wait_for_ui(session)

    # The page of a window that the user minimizes during the splash answers the host, which would otherwise show a
    # message that the page does not respond. The window comes back complete: at its place, with the page all over it
    # and the keys in the page. The error log then does not hold that Windows refused the keys to the page of a
    # minimized window.
    def test_a_window_minimized_during_the_splash_comes_back_complete(self) -> None:
        with self.session(self.start_minimized) as session:
            self.wait_for_output(session, "minimize the window during the splash", PAGE_ANSWERED, START_SECONDS)
            self.assertIs(ShowState.MINIMIZED, session.read_window().show_state)
            self.restore(session)
            self.wait_for_ui(session)
            wait_for_place(session, "restore the window", self.splash_place)
            self.wait_for_layout(session)
            self.add_tab(session)

    # A shortcut set to "Run: Minimized" starts the app too. Tao, the window library of the host, hides the window first
    # and shows it then, so that the window opens as from any other shortcut.
    @unittest.skipUnless(sys.platform == WINDOWS, "Only shortcuts of Windows hold how the window shows.")
    def test_a_shortcut_that_starts_minimized_opens_the_app(self) -> None:
        with self.session(self.target.app.launch_minimized) as session:
            self.check_start_place(session)
            self.add_tab(session)

    # Command+Q ends the app without an error, through the menu that the app gives macOS.
    @unittest.skipUnless(sys.platform == MAC, "Only macOS ends an app with a key of its menu.")
    def test_command_and_q_end_the_app(self) -> None:
        with self.session() as session:
            self.wait_for_ui(session)
            session.actions.press_keys(Key.COMMAND, "q")
            session.expect_clean_exit("press Command+Q", WAIT_SECONDS)

    # A click on the close button ends the app without an error. The app opens again right after that, and its page
    # still answers once the web view of the closed app is gone.
    def test_the_app_opens_again_right_after_its_close(self) -> None:
        with self.session() as session:
            self.wait_for_ui(session)
            click_window_button(session, WindowButton.CLOSE)
            session.expect_clean_exit("click the close button", WAIT_SECONDS)

        with self.session() as session:
            self.wait_for_ui(session)
            self.clock.sleep(REOPENED_SECONDS)
            self.click_search_box(session)

    # Starts the app, waits until its .NET program answered, and has end end the app in the step. Checks that the
    # processes that belonged to the app are gone in time after it.
    def check_nothing_stays(self, step: str, end: Callable[[Session, psutil.Process], None]) -> None:
        with self.session() as session:
            self.wait_for_start(session, "start the .NET program", START_SECONDS)
            app = psutil.Process(self.target.app.process_id)
            self.assertEqual(1, len(dotnet_programs(app)))
            self.assertNotEqual([], page_processes(app))
            processes = started_processes(app)
            end(session, app)
            session.expect_clean_exit(step, WAIT_SECONDS)

        self.assertEqual([], psutil.wait_procs(processes, timeout=WAIT_SECONDS)[1])

    # A click on the close button leaves no process of the app behind.
    def test_a_closed_app_leaves_no_process(self) -> None:
        self.check_nothing_stays("close the app", lambda session, _: click_window_button(session, WindowButton.CLOSE))

    # An app of which only its own process is killed leaves none behind.
    def test_a_killed_app_leaves_no_process(self) -> None:
        self.check_nothing_stays("kill the app", lambda _, app: app.kill())
