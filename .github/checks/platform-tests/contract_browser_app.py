# Contract tests of the target that browser_target makes from a system's browser driver: its start, its page errors, its
# evidence and its end, with a fake browser and the real test server.
import io
import unittest

from browsers.browser_driver import BrowserDriver
from browsers.browser_target import browser_target
from browsers.planted_files import PLANT_PATH
from browsers.report_kind import ReportKind
from driver.driver_error import DriverError
from driver.session import Session
from driver.step_failure import StepFailure
from fakes.controls import SEARCH_BOX, button, content
from fakes.fake_browser_launcher import FakeBrowserLauncher
from fakes.fake_camera import FakeCamera
from fakes.fake_publication import FakePublication, request
from fakes.fake_target import FakeTarget
from fakes.leaving_control_reader import LeavingControlReader
from fakes.page_messages import PageMessages


# The target of a browser on fakes.
class BrowserAppTests(unittest.TestCase):
    # Builds a target whose browser window holds a toolbar and the app's page with a text box.
    def setUp(self) -> None:
        self.files = FakePublication()
        self.addCleanup(self.files.remove)
        self.fake = FakeTarget()
        self.fake.control_reader.root = content(button("Reload"), content(SEARCH_BOX))
        self.launcher = FakeBrowserLauncher(self.fake.events)
        self.output = io.StringIO()
        self.address = ""
        self.messages = PageMessages()
        self.launcher.show = self.load
        self.window_controls = LeavingControlReader(self.fake.control_reader, 0)
        self.driver = BrowserDriver(self.launcher, self.fake.input_device, self.fake.window_reader,
            self.window_controls, FakeCamera(self.fake.events), lambda: "1 browser tab", frozenset())
        self.target = browser_target(self.driver, self.fake.clock, self.files.publication, self.files.scripts).target

    # Loads the page at the address and then the app, whose report script starts.
    def load(self, address: str) -> None:
        self.assertEqual(200, request(address)[0])
        self.address = address.removesuffix(PLANT_PATH)
        self.send(ReportKind.STARTED, Isolated=True)

    # Sends the server the page's next message.
    def send(self, kind: ReportKind, **fields: object) -> None:
        self.assertEqual(200, request(self.address + "page-reports/reports", self.messages.next(kind, **fields))[0])

    # A session for a case on the target.
    def session(self) -> Session:
        return Session("a case in a browser", self.target, self.fake.clock, self.output)

    # A case that passes opens the page, reads the page's controls alone, closes the browser and stops the server.
    def test_a_passing_case_opens_the_page_and_closes_the_browser(self) -> None:
        with self.session() as session:
            self.assertEqual((SEARCH_BOX,), session.read_controls().children)

        self.assertEqual("open browser", self.fake.events[0])
        self.assertEqual("close browser", self.fake.events[-1])
        self.assertEqual("", self.output.getvalue())

        with self.assertRaises(OSError):
            request(self.address)

    # The browser opens the page that has it remember the game files, or the app itself when it shall remember none.
    def test_the_browser_remembers_the_game_files_unless_told_otherwise(self) -> None:
        opened = []

        # Notes the address and loads the page.
        def show(address: str) -> None:
            opened.append(address)
            self.load(address)

        self.launcher.show = show

        with self.session():
            self.assertEqual([self.address + PLANT_PATH], opened)

        self.target = browser_target(self.driver, self.fake.clock, self.files.publication, self.files.scripts,
            plants_files=False).target

        with self.session():
            self.assertEqual(self.address, opened[-1])

    # A control leaves the window while the app's start, before the Session reads, looks for the text box. The start
    # reads again.
    def test_a_control_that_leaves_during_a_read_does_not_fail_the_start(self) -> None:
        self.window_controls.leaving = 1

        with self.session() as session:
            self.assertEqual((SEARCH_BOX,), session.read_controls().children)

    # A fault: the page throws during a case that raised nothing. The case fails and names the error, and the evidence
    # holds the page's reports.
    def test_a_page_error_fails_the_case(self) -> None:
        with self.assertRaises(StepFailure) as raised:
            with self.session():
                self.send(ReportKind.ERROR, Text="TypeError: tab is undefined")

        self.assertEqual("the end of the case: expected no uncaught error; last observed 1 uncaught errors: TypeError: "
            "tab is undefined", str(raised.exception))
        self.assertIn("Output of the page's reports:\npage loaded, isolated\nerror: TypeError: tab is undefined\n",
            self.output.getvalue())

    # An error of one case does not count in the next.
    def test_a_new_start_forgets_the_errors_of_the_case_before(self) -> None:
        with self.assertRaises(StepFailure):
            with self.session():
                self.send(ReportKind.ERROR, Text="TypeError: tab is undefined")

        with self.session():
            self.assertEqual((), self.target.app.new_errors())

    # A fault: the page throws before it shows a control. The start fails at once and names the error.
    def test_a_page_error_during_the_start_fails_the_start(self) -> None:
        self.fake.control_reader.root = content(button("Reload"), content())

        # Loads the page, which reports an error at once.
        def show(address: str) -> None:
            self.load(address)
            self.send(ReportKind.ERROR, Text="Error: no runtime")

        self.launcher.show = show

        with self.assertRaisesRegex(StepFailure, "start the app in the browser: expected no uncaught error; last "
            "observed 1 uncaught errors: Error: no runtime"):
            self.session().__enter__()

        self.assertEqual("close browser", self.fake.events[-1])

    # A fault: the only text box is the browser's address bar. The start waits for one of the page and fails.
    def test_a_page_without_a_text_box_fails_the_start(self) -> None:
        self.fake.control_reader.root = content(SEARCH_BOX, content(button("Reload")))

        with self.assertRaisesRegex(StepFailure, "shows a text box within 60 seconds; last observed {'reports': True, "
            "'text box': False}"):
            self.session().__enter__()

    # A fault: the page never reports, so that its errors and keys would go unseen. The start fails.
    def test_a_page_that_does_not_report_fails_the_start(self) -> None:
        self.launcher.show = request

        with self.assertRaisesRegex(StepFailure, "last observed {'reports': False, 'text box': True}"):
            self.session().__enter__()

    # A fault: the browser does not close. The server still stops.
    def test_the_server_stops_when_the_browser_does_not_close(self) -> None:
        self.launcher.close_error = DriverError("the browser did not close")

        with self.assertRaisesRegex(DriverError, "the browser did not close"):
            with self.session():
                pass

        with self.assertRaises(OSError):
            request(self.address)
