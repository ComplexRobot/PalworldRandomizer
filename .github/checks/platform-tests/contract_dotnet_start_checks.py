# Contract tests of the checks of what the app tells the user when its .NET does not start, with a fake browser and the
# real test server.
import io
import unittest

from browsers.dotnet_start_checks import DotnetStartChecks
from browsers.faulty_dotnet_handler import DOTNET_SCRIPT
from browsers.page_toasts import LATE_TOAST, MISSING_TITLE, NOT_LOADED_TOAST
from browsers.report_kind import ReportKind
from driver.app_data import CLOSE_MESSAGE
from driver.control import Control
from fakes.controls import SEARCH_BOX, button, content
from fakes.fake_browser import FakeBrowser
from fakes.fake_publication import request
from fakes.page_messages import PageMessages

# The seconds after which the app shows the toast about a late .NET.
LIMIT_SECONDS = 60

OTHER_TOAST = ["Something went wrong", "planted"]


# The browser window with the app's page, which shows the toasts.
def page_with(*toasts: list[str]) -> Control:
    shown = [button(name) for toast in toasts for name in (*toast, CLOSE_MESSAGE)]
    return content(content(SEARCH_BOX, *shown))


# The checks on fakes.
class DotnetStartChecksTests(unittest.TestCase):
    # Builds the checks of a browser whose window holds the app's page.
    def setUp(self) -> None:
        self.browser = FakeBrowser(page_with())
        self.addCleanup(self.browser.files.remove)
        (self.browser.files.publication / DOTNET_SCRIPT).write_bytes(b"dotnet();")
        self.browser.launcher.show = self.load
        self.clock = self.browser.fake.clock
        self.messages = PageMessages()
        self.output = io.StringIO()
        self.checks = DotnetStartChecks(lambda handler: self.browser.target(handler=handler), self.clock, self.output)

    # Loads the page of the app, to which the page at the address goes.
    def load(self, address: str) -> None:
        self.browser.go_to_app(address)
        self.send(ReportKind.STARTED, Isolated=True)

    # Sends the server the page's next message.
    def send(self, kind: ReportKind, **fields: object) -> None:
        self.assertEqual(200, self.browser.send(self.messages.next(kind, **fields)))

    # Has the page show the toasts, and report the error of its .NET after them.
    def fail_with(self, *toasts: list[str]) -> None:
        self.show(*toasts)
        self.clock.act_at(0, lambda: self.send(ReportKind.ERROR, Text="TypeError: planted"))

    # Has the page load its .NET, which the server holds back until the check saw its toast, and show the toasts then.
    def load_dotnet(self, *toasts: list[str]) -> None:
        self.assertEqual(200, request(self.browser.address + DOTNET_SCRIPT)[0])
        self.send(ReportKind.DOTNET_LOADED)
        self.show(*toasts)

    # Has the page show the toasts.
    def show(self, *toasts: list[str]) -> None:
        self.browser.fake.control_reader.root = page_with(*toasts)

    # A page with the toast alone passes both checks of a failure, whose verdicts tell the error.
    def test_a_failure_with_its_toast_passes(self) -> None:
        for check in (self.checks.check_refused_file, self.checks.check_broken_connection):
            self.fail_with(NOT_LOADED_TOAST)

            self.assertTrue(check(), self.output.getvalue())

        self.assertEqual(2, self.output.getvalue().count("TypeError: planted"))

    # A fault: the page shows no toast, one with other advice, or a second one.
    def test_a_failure_without_its_toast_alone_fails(self) -> None:
        for toasts in ((), ([MISSING_TITLE, "planted"],), (OTHER_TOAST, NOT_LOADED_TOAST)):
            with self.subTest(toasts=toasts):
                self.fail_with(*toasts)

                self.assertFalse(self.checks.check_refused_file())
                self.assertIn(f"last observed {list(toasts)}", self.output.getvalue())

    # The evidence of a failure tells each request for the file of .NET, or that the browser did not ask for it.
    def test_a_failure_tells_the_requests_for_the_file(self) -> None:
        self.assertFalse(self.checks.check_refused_file())
        self.assertIn("The browser did not ask for it.", self.output.getvalue())

        self.clock.act_at(0, lambda: request(self.browser.address + DOTNET_SCRIPT))

        self.assertFalse(self.checks.check_refused_file())
        self.assertRegex(self.output.getvalue(), f"{DOTNET_SCRIPT}, asked for at .*: refused with 404 at ")

    # A fault: the toast shows, and the page reports no error.
    def test_a_failure_without_an_error_fails(self) -> None:
        self.show(NOT_LOADED_TOAST)

        self.assertFalse(self.checks.check_refused_file())
        self.assertIn("expected an error that the page reports", self.output.getvalue())

    # A page whose toast comes after a minute and goes once .NET has loaded passes.
    def test_a_late_start_with_its_toast_passes(self) -> None:
        self.clock.act_at(LIMIT_SECONDS, lambda: self.show(LATE_TOAST), self.load_dotnet)

        self.assertTrue(self.checks.check_late_start(), self.output.getvalue())

    # A fault: the toast comes at once.
    def test_a_late_start_with_a_toast_at_once_fails(self) -> None:
        self.show(LATE_TOAST)

        self.assertFalse(self.checks.check_late_start())
        self.assertIn("expected no toast", self.output.getvalue())

    # A fault: the toast gives other advice.
    def test_a_late_start_with_another_toast_fails(self) -> None:
        self.clock.act_at(LIMIT_SECONDS, lambda: self.show(OTHER_TOAST))

        self.assertFalse(self.checks.check_late_start())
        self.assertIn(f"last observed {[OTHER_TOAST]}", self.output.getvalue())

    # A fault: the toast stays once .NET has loaded.
    def test_a_late_start_whose_toast_stays_fails(self) -> None:
        self.clock.act_at(LIMIT_SECONDS, lambda: self.show(LATE_TOAST), lambda: self.load_dotnet(LATE_TOAST))

        self.assertFalse(self.checks.check_late_start())
        self.assertIn("expected the toasts []", self.output.getvalue())
