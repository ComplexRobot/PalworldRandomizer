# Live tests of how the published desktop app starts and ends: the place of its window on the screen, a window that is
# minimized during the splash, and the close button. live_desktop.py runs them.
import sys
import unittest
from contextlib import closing

from cases.window_button import WindowButton
from desktop.limits import START_SECONDS, WAIT_SECONDS
from desktop.window_steps import TITLE, Place, click_window_button, place, wait_for_place, wait_for_window
from desktop.window_test_case import LEAST_SIZE, ROUNDING, WindowTestCase
from driver.driver_error import DriverError
from driver.phases import SPLASH_SHOWN, UI_SHOWN
from driver.session import Session
from driver.show_state import ShowState
from driver.step_failure import StepFailure
from driver.systems import LINUX, WINDOWS

REOPENED_SECONDS = 3

# The width and the height of the started window on a screen with room for them, and the pixels by which a measured
# place may miss the expected one.
START_SIZE = (1000, 700)
TOLERANCE = 1

# The property in which X holds the sizes that a window asks for, and the place of the least width and height in it.
SIZE_HINTS = "WM_NORMAL_HINTS"
LEAST_SIZE_HINTS = slice(5, 7)

# The starts of the app in which a test tries to minimize the window before the UI shows, and the seconds between two
# looks for the splash.
SPLASH_STARTS = 5
SPLASH_POLL_SECONDS = 0.01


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
            self.assertEqual((TITLE, True, True, ShowState.NORMAL),
                (window.title, window.visible, window.foreground, window.show_state))

    # The window has its full size in the middle of the free area of the screen, as far as that has room.
    def test_the_started_window_lies_in_the_middle_of_the_free_area(self) -> None:
        with self.session() as session:
            self.check_start_place(session)

    # The window has its least size as soon as it shows, while its page still loads.
    @unittest.skipUnless(sys.platform == LINUX, "Only X tells another program the least size of a window.")
    def test_the_window_has_its_least_size_from_its_first_moment(self) -> None:
        from linux.app_windows import AppWindows
        from linux.x_server import XServer

        with closing(XServer()) as server, self.session_started_by(self.target.app.launch) as session:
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

    # A window that the user minimizes during the splash comes back complete: at its place, with the page all over it
    # and the keys in the page. The error log then holds neither that the page does not respond nor that Windows refused
    # the keys to the page of a minimized window. The test does not compare the place with the free area, which grows on
    # macOS when the Dock takes up the icon of the app, and whose read takes the keys from the app there.
    def test_a_window_minimized_during_the_splash_comes_back_complete(self) -> None:
        with self.session_started_by(self.start_minimized) as session:
            session.waits.hold("minimize the window during the splash", "one minimized window", session.read_window,
                lambda window: window.show_state is ShowState.MINIMIZED, self.system.traits.splash_minimized_seconds)
            self.target.app.restore()
            wait_for_window(session, "restore the window", "a normal window with the keys",
                lambda window: window.show_state is ShowState.NORMAL and window.foreground)
            self.wait_for_ui(session)
            wait_for_place(session, "restore the window", self.splash_place)
            self.wait_for_layout(session)
            self.add_tab(session)

    # A shortcut set to "Run: Minimized" starts the app too. Tao, the window library of the host, hides the window first
    # and shows it then, so that the window opens as from any other shortcut.
    @unittest.skipUnless(sys.platform == WINDOWS, "Only shortcuts of Windows hold how the window shows.")
    def test_a_shortcut_that_starts_minimized_opens_the_app(self) -> None:
        with self.session_started_by(self.target.app.launch_minimized) as session:
            self.check_start_place(session)
            self.add_tab(session)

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
