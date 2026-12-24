# Contract tests of the checks of the app's start in a browser, with a fake browser and the real test server.
import io
import unittest

from browsers.browser_driver import BrowserDriver
from browsers.browser_target import browser_target
from browsers.report_kind import ReportKind
from browsers.start_checks import StartChecks
from driver.control import Control
from driver.key import Key
from driver.rectangle import Rectangle
from driver.role import Role
from fakes.controls import content
from fakes.fake_browser_launcher import FakeBrowserLauncher
from fakes.fake_camera import FakeCamera
from fakes.fake_publication import FakePublication, request
from fakes.fake_target import FakeTarget
from fakes.page_messages import PageMessages

SEARCH_BOX = Control(Role.TEXT_BOX, "Search", Rectangle(300, 100, 400, 30), "", 0, False, False, ())


# The checks on fakes.
class StartChecksTests(unittest.TestCase):
    # Builds the checks of a browser whose window holds the app's page with a text box.
    def setUp(self) -> None:
        self.files = FakePublication()
        self.addCleanup(self.files.remove)
        self.fake = FakeTarget()
        self.fake.control_reader.root = content(content(SEARCH_BOX))
        self.launcher = FakeBrowserLauncher(self.fake.events)
        self.output = io.StringIO()
        self.address = ""
        driver = BrowserDriver(self.launcher, self.fake.input_device, self.fake.window_reader,
            self.fake.control_reader, FakeCamera(self.fake.events), lambda: "1 browser tab", frozenset())
        self.checks = StartChecks(browser_target(driver, self.fake.clock, self.files.publication, self.files.scripts),
            self.fake.clock, self.output)

    # Loads the page at the time, cross-origin isolated, and reports the kinds after its start.
    def load(self, time: float, *kinds: ReportKind) -> None:
        messages = PageMessages(time)
        texts = [messages.next(ReportKind.STARTED, Isolated=True), *map(messages.next, kinds)]

        for text in texts:
            self.assertEqual(200, request(self.address + "page-reports/reports", text)[0])

    # Lets the browser load the page once with the kinds of reports, and again on a press of the last key.
    def show_page(self, *kinds: ReportKind) -> None:
        press_key = self.fake.input_device.press_key

        # Notes the address and loads the page.
        def show(address: str) -> None:
            self.address = address
            self.load(1.5, *kinds)

        # Notes the press and loads the page on the last key of the hard reload.
        def press(key: Key | str) -> None:
            press_key(key)

            if key == "r":
                self.load(2.5)

        self.launcher.show = show
        self.fake.input_device.press_key = press

    # A page whose .NET has loaded gets the keys, and one more load passes the check.
    def test_a_page_that_loads_again_passes(self) -> None:
        self.show_page(ReportKind.DOTNET_LOADED)

        self.assertTrue(self.checks.check_hard_reload(), self.output.getvalue())
        self.assertIn("press r", self.fake.events)

    # A fault: .NET never loads. The check fails without a press, which would leave .NET with an error.
    def test_a_page_whose_dotnet_still_loads_gets_no_keys(self) -> None:
        self.show_page()

        self.assertFalse(self.checks.check_hard_reload())
        self.assertNotIn("press r", self.fake.events)
        self.assertIn("load .NET: expected a page whose .NET has loaded", self.output.getvalue())
