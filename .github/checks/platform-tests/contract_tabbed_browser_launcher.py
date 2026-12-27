# Contract tests of TabbedBrowserLauncher: the state in which it leaves a browser, and the faults of a start.
import unittest
from dataclasses import replace
from math import inf
from unittest import mock

from browsers.small_window_launcher import HEIGHT, WIDTH, SmallWindowLauncher
from browsers.tabbed_browser_launcher import (BLANK_PAGE, CLOSED_PAGE, CLOSED_TITLE, TAB_LIMIT_SECONDS,
    TabbedBrowserLauncher)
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
            InputActions(self.browser, self.fake.window_reader), (Key.CONTROL, "9"), (Key.CONTROL, "w"), self.activate,
            self.fake.clock)

    # Brings the browser's window to the foreground.
    def activate(self) -> None:
        self.fake.events.append("activate")
        self.fake.window_reader.state = replace(self.fake.window_reader.state, foreground=True)

    # The browser holds a blank tab, then the address, and one closed tab that showed a page. Each key goes out once.
    def test_an_open_leaves_a_blank_tab_the_address_and_one_closed_tab(self) -> None:
        self.launcher.open(ADDRESS)

        self.assertEqual([BLANK_PAGE, ADDRESS], self.browser.names)
        self.assertEqual(1, self.browser.selected)
        self.assertEqual([CLOSED_TITLE], self.browser.closed)
        self.assertEqual("2 browser tabs", self.launcher.describe_state())
        self.assertNotIn("activate", self.fake.events)
        self.assertEqual((1, 1), (self.fake.events.count("press 9"), self.fake.events.count("press w")))

    # The window without tabs opens with the address and its size, and comes to the foreground without a key.
    def test_a_window_without_tabs_holds_the_address_alone(self) -> None:
        self.fake.window_reader.state = replace(self.fake.window_reader.state, foreground=False)

        SmallWindowLauncher(self.launcher).open(ADDRESS)

        self.assertEqual([f"--app={ADDRESS}", f"--window-size={WIDTH},{HEIGHT}"], self.browser.names)
        self.assertEqual(["activate"], [event for event in self.fake.events if event != "read window"])

    # A browser that selects the last of the opened tabs, as Safari does, ends in the same state.
    def test_a_browser_that_selects_the_last_opened_tab_ends_in_the_same_state(self) -> None:
        self.browser.opened_tab = 2
        launcher = TabbedBrowserLauncher(self.browser, self.window_controls, self.fake.window_reader,
            InputActions(self.browser, self.fake.window_reader), (Key.CONTROL, "9"), (Key.CONTROL, "w"), self.activate,
            self.fake.clock, 2)

        launcher.open(ADDRESS)

        self.assertEqual([BLANK_PAGE, ADDRESS], self.browser.names)
        self.assertEqual(1, self.browser.selected)
        self.assertEqual([CLOSED_TITLE], self.browser.closed)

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

    # The browser gives the foreground away as it selects the tab to close. The launcher asks for it before it presses
    # the key that closes the tab.
    def test_a_foreground_lost_as_a_tab_is_selected_is_asked_for_again(self) -> None:
        read_controls = self.browser.read_controls
        lost: list[int] = []

        # Reads the controls, and takes the foreground away once, when tab 2 is selected.
        def read_and_lose_the_foreground() -> Control:
            if self.browser.selected == 2 and not lost:
                lost.append(self.browser.selected)
                self.fake.window_reader.state = replace(self.fake.window_reader.state, foreground=False)

            return read_controls()

        with mock.patch.object(self.browser, "read_controls", read_and_lose_the_foreground):
            self.launcher.open(ADDRESS)

        self.assertEqual(1, self.fake.events.count("activate"))
        self.assertLess(self.fake.events.index("activate"), self.fake.events.index("press w"))
        self.assertEqual([CLOSED_TITLE], self.browser.closed)

    # The browser loses the first press of the keys that select the tab to close. The launcher presses them again.
    def test_a_lost_press_for_the_last_tab_is_repeated(self) -> None:
        self.browser.lost_selections = 1

        self.launcher.open(ADDRESS)

        self.assertEqual((2, 1), (self.fake.events.count("press 9"), self.fake.events.count("press w")))
        self.assertEqual([CLOSED_TITLE], self.browser.closed)

    # A fault: the browser never selects the tab to close, however often the launcher presses the keys. The start fails
    # at its limit, before a key closes the wrong tab.
    def test_a_tab_that_is_not_selected_fails_the_start(self) -> None:
        self.browser.lost_selections = inf

        with self.assertRaisesRegex(StepFailure, "select the tab to close: expected 3 browser tabs, tab 3 selected and "
            f"named '{CLOSED_TITLE}' within {TAB_LIMIT_SECONDS} seconds; last observed .*selected=True"):
            self.launcher.open(ADDRESS)

        self.assertGreater(self.fake.events.count("press 9"), 1)
        self.assertLess(self.fake.events.count("press 9"), TAB_LIMIT_SECONDS)
        self.assertEqual([], self.browser.closed)

    # A fault: the last tab is selected but never gets its title. The launcher waits for it without another press.
    def test_a_selected_tab_without_its_title_gets_no_second_press(self) -> None:
        self.browser.titles.clear()

        with self.assertRaisesRegex(StepFailure, "select the tab to close"):
            self.launcher.open(ADDRESS)

        self.assertEqual(1, self.fake.events.count("press 9"))

    # A fault: the browser loses the keys that close the tab. The start fails without another press, because a second
    # one could close the tab of the app.
    def test_a_lost_press_that_closes_a_tab_is_not_repeated(self) -> None:
        press_key = self.browser.press_key

        # Loses W and passes every other key on.
        def lose_the_close(key: Key | str) -> None:
            if key == "w":
                self.fake.events.append("lose w")
            else:
                press_key(key)

        with (mock.patch.object(self.browser, "press_key", lose_the_close),
            self.assertRaisesRegex(StepFailure, "close the tab: expected 2 browser tabs")):
            self.launcher.open(ADDRESS)

        self.assertEqual(1, self.fake.events.count("lose w"))

    # A fault: the browser exits as it starts. The start fails at once and says so.
    def test_a_browser_that_exits_fails_the_start(self) -> None:
        self.browser.start = lambda *addresses: None

        with self.assertRaisesRegex(DriverError, "the browser exited during its start"):
            self.launcher.open(ADDRESS)

        self.assertEqual(0, self.fake.clock.now())
