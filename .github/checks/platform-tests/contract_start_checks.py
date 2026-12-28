# Contract tests of the checks of the app's start in a browser, with a fake browser and the real test server.
import io
import unittest

from browsers.report_kind import ReportKind
from browsers.start_checks import StartChecks
from browsers.start_limits import RELOAD_SECONDS
from cases.shortcuts import RELOAD_KEY
from driver.key import Key
from fakes.controls import SEARCH_BOX, content
from fakes.fake_browser import FakeBrowser
from fakes.page_messages import PageMessages


# The checks on fakes.
class StartChecksTests(unittest.TestCase):
    # Builds the checks of a browser whose window holds the app's page with a text box.
    def setUp(self) -> None:
        self.browser = FakeBrowser(content(content(SEARCH_BOX)))
        self.addCleanup(self.browser.files.remove)
        self.fake = self.browser.fake
        self.output = io.StringIO()
        self.checks = StartChecks(self.browser.target(), self.fake.clock, self.output)

    # Loads the page at the time, cross-origin isolated, and reports the kinds after its start.
    def load(self, time: float, *kinds: ReportKind) -> None:
        messages = PageMessages(time)
        texts = [messages.next(ReportKind.STARTED, Isolated=True), *map(messages.next, kinds)]

        for text in texts:
            self.assertEqual(200, self.browser.send(text))

    # Lets the browser load the page once with the kinds of reports, and again with those of the second load once the
    # seconds passed after a press of the last key.
    def show_page(self, *kinds: ReportKind, again: tuple[ReportKind, ...] = (), seconds: float = 0) -> None:
        press_key = self.fake.input_device.press_key

        # Notes the address of the app and loads the page.
        def show(address: str) -> None:
            self.browser.go_to_app(address)
            self.load(1.5, *kinds)

        # Notes the press and has the page load again after the last key of the hard reload.
        def press(key: Key | str) -> None:
            press_key(key)

            if key == RELOAD_KEY:
                self.fake.clock.act_at(self.fake.clock.now() + seconds, lambda: self.load(2.5, *again))

        self.browser.launcher.show = show
        self.fake.input_device.press_key = press

    # A page whose .NET has loaded gets the keys, and one more load whose .NET loads too passes the check.
    def test_a_page_that_loads_again_passes(self) -> None:
        self.show_page(ReportKind.DOTNET_LOADED, again=(ReportKind.DOTNET_LOADED,))

        self.assertTrue(self.checks.check_hard_reload(), self.output.getvalue())
        self.assertIn("press r", self.fake.events)

    # A fault: .NET never loads. The check fails without a press, which would leave .NET with an error.
    def test_a_page_whose_dotnet_still_loads_gets_no_keys(self) -> None:
        self.show_page()

        self.assertFalse(self.checks.check_hard_reload())
        self.assertNotIn("press r", self.fake.events)
        self.assertIn("load .NET: expected a page whose .NET has loaded", self.output.getvalue())

    # A fault: the page loads again, but only after longer than a healthy reload ever takes. The check fails.
    def test_a_page_that_takes_long_to_load_again_fails(self) -> None:
        self.show_page(ReportKind.DOTNET_LOADED, again=(ReportKind.DOTNET_LOADED,), seconds=RELOAD_SECONDS + 1)

        self.assertFalse(self.checks.check_hard_reload())
        self.assertIn(f"a text box within {RELOAD_SECONDS} seconds; last observed (1, True)", self.output.getvalue())

    # A fault: the page loads again, and its .NET hangs. The check fails, although that of the first load has loaded.
    def test_a_page_whose_dotnet_hangs_after_the_reload_fails(self) -> None:
        self.show_page(ReportKind.DOTNET_LOADED)

        self.assertFalse(self.checks.check_hard_reload())
        self.assertIn("load .NET after Control+Shift+R: expected a page whose .NET has loaded", self.output.getvalue())
