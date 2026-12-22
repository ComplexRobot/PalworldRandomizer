# Contract tests of TabbedBrowserLauncher: the state in which it leaves a browser, and the faults of a start.
import unittest
from dataclasses import replace
from unittest import mock

from browsers.tabbed_browser_launcher import BLANK_PAGE, CLOSED_PAGE, CLOSED_TITLE, TabbedBrowserLauncher
from driver.control import Control
from driver.driver_error import DriverError
from driver.input_actions import InputActions
from driver.key import Key
from driver.step_failure import StepFailure
from fakes.fake_tabbed_browser import FakeTabbedBrowser
from fakes.fake_target import FakeTarget
from fakes.leaving_control_reader import LeavingControlReader

ADDRESS = "http://127.0.0.1:8000/PalworldRandomizer/"


# The launcher on a fake browser.
class TabbedBrowserLauncherTests(unittest.TestCase):
    # Builds the launcher for a browser that gives the page to close its title.
    def setUp(self) -> None:
        self.fake = FakeTarget()
        self.browser = FakeTabbedBrowser(self.fake.events)
        self.browser.titles[CLOSED_PAGE.as_uri()] = CLOSED_TITLE
        self.window_controls = LeavingControlReader(self.browser, 0)
        self.launcher = TabbedBrowserLauncher(self.browser, self.window_controls, self.fake.window_reader,
            InputActions(self.browser, self.fake.window_reader), (Key.CONTROL, "w"), self.activate, self.fake.clock)

    # Brings the browser's window to the foreground.
    def activate(self) -> None:
        self.fake.events.append("activate")
        self.fake.window_reader.state = replace(self.fake.window_reader.state, foreground=True)

    # The browser holds a blank tab, then the address, and one closed tab that showed a page.
    def test_an_open_leaves_a_blank_tab_the_address_and_one_closed_tab(self) -> None:
        self.launcher.open(ADDRESS)

        self.assertEqual([BLANK_PAGE, ADDRESS], self.browser.names)
        self.assertEqual([CLOSED_TITLE], self.browser.closed)
        self.assertEqual("2 browser tabs, 1 closed", self.launcher.describe_state())
        self.assertNotIn("activate", self.fake.events)

    # A control leaves the window while the launcher, which has no Session, reads the tabs. The start reads again.
    def test_a_control_that_leaves_during_a_read_does_not_fail_the_start(self) -> None:
        self.window_controls.leaving = 1

        self.launcher.open(ADDRESS)

        self.assertEqual([BLANK_PAGE, ADDRESS], self.browser.names)

    # The page to close holds the title that the launcher waits for.
    def test_the_page_to_close_holds_its_title(self) -> None:
        self.assertIn(f"<title>{CLOSED_TITLE}</title>", CLOSED_PAGE.read_text(encoding="utf-8"))

    # Another window has the foreground when the browser starts. The launcher asks for it before it presses a key.
    def test_a_browser_in_the_background_is_brought_to_the_foreground(self) -> None:
        self.fake.window_reader.state = replace(self.fake.window_reader.state, foreground=False)

        self.launcher.open(ADDRESS)

        self.assertEqual(1, self.fake.events.count("activate"))
        self.assertLess(self.fake.events.index("activate"), self.fake.events.index("press Control"))

    # The browser gives the foreground away while it opens the tab to close. The launcher asks for it before it presses
    # a key.
    def test_a_foreground_lost_as_a_tab_opens_is_asked_for_again(self) -> None:
        open_tab = self.browser.open_tab
        read_controls = self.browser.read_controls
        opened: list[str] = []

        def read_and_lose_the_foreground() -> Control:
            if opened:
                opened.clear()
                self.fake.window_reader.state = replace(self.fake.window_reader.state, foreground=False)

            return read_controls()

        def open_and_note(address: str) -> None:
            open_tab(address)
            opened.append(address)

        with (mock.patch.object(self.browser, "open_tab", open_and_note),
            mock.patch.object(self.browser, "read_controls", read_and_lose_the_foreground)):
            self.launcher.open(ADDRESS)

        self.assertEqual(2, self.fake.events.count("activate"))
        self.assertLess(self.fake.events.index("activate"), self.fake.events.index("press Control"))
        self.assertEqual([CLOSED_TITLE], self.browser.closed)

    # A fault: the browser leaves a new tab in the background. The start fails before a key closes the wrong tab.
    def test_a_tab_that_is_not_selected_fails_the_start(self) -> None:
        self.browser.selects_new_tabs = False

        with self.assertRaisesRegex(StepFailure, "open the tab to close: expected 2 browser tabs, the last one"):
            self.launcher.open(ADDRESS)

        self.assertEqual([], self.browser.closed)

    # A fault: the browser exits as it starts. The start fails at once and says so.
    def test_a_browser_that_exits_fails_the_start(self) -> None:
        self.browser.start = lambda address: None

        with self.assertRaisesRegex(DriverError, "the browser exited during its start"):
            self.launcher.open(ADDRESS)

        self.assertEqual(0, self.fake.clock.now())
