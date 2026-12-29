# Contract tests of the server of the published browser app, alone and with the report script, on a small publication.
import io
import json
import time
import unittest
from contextlib import redirect_stderr
from http.client import RemoteDisconnected
from unittest import mock

from browsers.icons_report import ICONS_TAG
from browsers.page_orders import PageOrders
from browsers.page_reports import PageReports
from browsers.planted_files import FILE_AS_HANDLE, PLANT_PAGE, PLANT_PATH
from browsers.publication_handler import PublicationHandler
from browsers.publication_server import PublicationServer
from browsers.report_kind import ReportKind
from browsers.reporting_handler import REPORT_FOLDER
from browsers.reporting_server import REPORT_SCRIPT, reporting_server
from driver.driver_error import DriverError
from fakes.fake_publication import PAGE, FakePublication, request
from fakes.page_messages import LATER_LOAD, PageMessages

# The paths of the report script, of the reports and of the present order below the address of the server.
SCRIPT_PATH = REPORT_FOLDER + REPORT_SCRIPT
REPORTS_PATH = f"{REPORT_FOLDER}reports"
ORDER_PATH = f"{REPORT_FOLDER}order"

# The page with the tags of the report script and of the report on the icons right after its head tag.
REPORTED_PAGE = PAGE.replace(b"<head>",
    f'<head><script type="module" src="{SCRIPT_PATH}"></script>'.encode() + ICONS_TAG)

# The name of the contents in the orders, and the selector of the element that gets them.
CONTENTS = "Text box"
SELECTOR = ".page"


# The two servers on a small publication.
class PublicationServerTests(unittest.TestCase):
    # Writes the publication.
    def setUp(self) -> None:
        self.files = FakePublication()
        self.addCleanup(self.files.remove)
        self.reports = PageReports()
        self.orders = PageOrders()

    # A server of the publication that refuses the file names.
    def plain_server(self, refused: frozenset[str] = frozenset()) -> PublicationServer:
        server = PublicationServer(self.files.publication, refused)
        self.addCleanup(server.stop)
        return server

    # A server of the publication with the report script.
    def server_with_reports(self) -> PublicationServer:
        server = reporting_server(self.files.publication, self.files.scripts, self.reports, self.orders)
        self.addCleanup(server.stop)
        return server

    # The files lie under the subpath, each with the type a browser requires, and the page is the published one.
    def test_the_publication_is_served_under_the_subpath(self) -> None:
        server = self.plain_server()

        self.assertEqual((200, "text/html", PAGE), request(server.address))
        self.assertEqual((200, "text/javascript", b"start();"), request(server.address + "Host.js"))
        self.assertEqual(("/PalworldRandomizer/", "/PalworldRandomizer/Host.js"), server.paths)

    # Both servers have the page that makes the browser remember the game files, with the names that the app reads.
    def test_the_page_that_plants_the_game_files_is_served(self) -> None:
        for server in (self.plain_server(), self.server_with_reports()):
            self.assertEqual((200, "text/html", PLANT_PAGE), request(server.address + PLANT_PATH))

        self.assertIn(b'indexedDB.open("Palworld-Randomizer", 1)', PLANT_PAGE)

    # The page of a server that plants the files reads those of Safari, and no other page does.
    def test_only_a_server_that_plants_files_lets_the_app_read_those_of_safari(self) -> None:
        planting = reporting_server(self.files.publication, self.files.scripts, self.reports, self.orders,
            plants_files=True)
        self.addCleanup(planting.stop)

        self.assertIn(FILE_AS_HANDLE, request(planting.address)[2])
        self.assertNotIn(FILE_AS_HANDLE, request(self.server_with_reports().address)[2])

    # A path outside the subpath and a refused file name give 404 and are kept among the paths.
    def test_a_path_outside_the_subpath_and_a_refused_file_give_404(self) -> None:
        server = self.plain_server(frozenset({"Host.js"}))

        self.assertEqual(404, request(server.address.replace("PalworldRandomizer/", "Host.js"))[0])
        self.assertEqual(404, request(server.address + "Host.js")[0])
        self.assertEqual(("/Host.js", "/PalworldRandomizer/Host.js"), server.paths)

    # The server without reports adds nothing: it serves no report script and takes no message.
    def test_the_server_without_reports_takes_no_message(self) -> None:
        server = self.plain_server()

        self.assertEqual(404, request(server.address + SCRIPT_PATH)[0])
        self.assertEqual(501, request(server.address + REPORTS_PATH, "")[0])

    # The server starts without a look for the name of the computer, which takes 35 seconds on macOS.
    def test_the_start_looks_for_no_name(self) -> None:
        with mock.patch("socket.getfqdn", side_effect=AssertionError("a look for the name")):
            self.plain_server()

    # The server prints nothing when the browser closes the connection during an answer, and prints every other error.
    def test_a_closed_connection_prints_no_error(self) -> None:
        server = self.plain_server()

        for error, is_printed in ((BrokenPipeError, False), (ConnectionResetError, False),
            (ConnectionAbortedError, False), (PermissionError, True)):
            with (self.subTest(error.__name__), redirect_stderr(io.StringIO()) as printed,
                mock.patch.object(PublicationHandler, "send_file", side_effect=error)):
                self.assertRaises(RemoteDisconnected, request, server.address)
                self.assertEqual(is_printed, error.__name__ in printed.getvalue())

    # The server holds back the script of the service worker for the seconds, and no other file.
    def test_the_script_of_the_service_worker_is_held_back(self) -> None:
        (self.files.publication / "IsolationWorker.js").write_bytes(b"work();")
        server = reporting_server(self.files.publication, self.files.scripts, self.reports, self.orders, 1)
        self.addCleanup(server.stop)
        start = time.monotonic()
        self.assertEqual(b"start();", request(server.address + "Host.js")[2])
        self.assertLess(time.monotonic() - start, 1)
        self.assertEqual(b"work();", request(server.address + "IsolationWorker.js")[2])
        self.assertGreaterEqual(time.monotonic() - start, 1)

    # The served copy of the page loads the report script first, and the published file stays as it was.
    def test_the_report_script_is_added_to_the_served_page_alone(self) -> None:
        server = self.server_with_reports()

        self.assertEqual((200, "text/html", REPORTED_PAGE), request(server.address))
        self.assertEqual((200, "text/html", REPORTED_PAGE), request(server.address + "index.html"))
        self.assertEqual((200, "text/javascript", b"report();"), request(server.address + SCRIPT_PATH))
        self.assertEqual((200, "text/javascript", b"start();"), request(server.address + "Host.js"))
        self.assertEqual(PAGE, (self.files.publication / "index.html").read_bytes())
        self.assertEqual({"index.html", "Host.js"}, {file.name for file in self.files.publication.iterdir()})

    # Messages reach the reports, which put them in the order the page sent them.
    def test_messages_reach_the_reports_in_the_order_of_the_page(self) -> None:
        server = self.server_with_reports()
        messages = PageMessages()
        first = messages.next(ReportKind.KEY_UP, Code="KeyT")
        second = messages.next(ReportKind.FOCUS_LOST)
        third = messages.next(ReportKind.FILE_KEPT, Name="Archive")
        reloaded = PageMessages(LATER_LOAD).next(ReportKind.STARTED, Isolated=False)

        for message in (reloaded, third, second, first):
            self.assertEqual(200, request(server.address + REPORTS_PATH, message)[0])

        self.assertEqual(["KeyT up", "focus lost", "Archive saved for the next visit", "page loaded"],
            [str(report) for report in self.reports.all()])
        self.assertEqual((), self.reports.errors())

    # The server gives the present order, each with a higher number, and an empty text without one.
    def test_the_page_reads_the_present_order(self) -> None:
        address = self.server_with_reports().address + ORDER_PATH

        self.assertEqual((200, "application/json", b""), request(address))
        self.assertEqual(1, self.orders.order_put(CONTENTS, SELECTOR, False))
        self.assertEqual({"Number": 1, "Kind": "Put", "Name": CONTENTS, "Selector": SELECTOR, "Grows": False},
            json.loads(request(address)[2]))
        self.orders.withdraw()
        self.assertEqual(b"", request(address)[2])
        self.assertEqual(2, self.orders.order_read(CONTENTS))
        self.assertEqual({"Number": 2, "Kind": "Read", "Name": CONTENTS}, json.loads(request(address)[2]))
        self.assertEqual(3, self.orders.order_state())
        self.assertEqual({"Number": 3, "Kind": "State"}, json.loads(request(address)[2]))

    # The report on the icons holds their names, and comes before every report of the report script.
    def test_the_report_on_the_icons_comes_first(self) -> None:
        self.reports.receive(PageMessages().next(ReportKind.KEY_UP, Code="KeyT"))
        self.reports.receive(json.dumps({"Load": 0, "Sequence": 0, "Kind": "Icons", "Names": ["Pal.png"]}))

        self.assertEqual(["icons in the database: ['Pal.png']", "KeyT up"],
            [str(report) for report in self.reports.all()])

    # A fault: messages that are no JSON, of an unknown kind, without a field and with a field of another type. The
    # server refuses each, and each counts as an error of the page.
    def test_a_message_that_is_no_report_is_refused_and_counts_as_an_error(self) -> None:
        server = self.server_with_reports()
        bad = ("no JSON", "[]", '{"Load": 1, "Sequence": 1, "Kind": "Other"}',
            '{"Load": 1, "Sequence": 1, "Kind": "KeyUp"}', '{"Load": 1, "Sequence": 1, "Kind": "KeyUp", "Code": 1}')

        for message in bad:
            with self.subTest(message):
                self.assertEqual(400, request(server.address + REPORTS_PATH, message)[0])
                self.assertIn(message, self.reports.errors()[-1])

        self.assertEqual(len(bad), len(self.reports.errors()))
        self.assertEqual((), self.reports.all())

    # A fault: the compiled script is missing, or the page holds no head tag to add it to. The server does not start.
    def test_a_page_that_cannot_report_starts_no_server(self) -> None:
        (self.files.publication / "index.html").write_bytes(b"<html></html>")

        with self.assertRaisesRegex(DriverError, "holds 0 <head> tags"):
            self.server_with_reports()

        (self.files.scripts / "PageReports" / "ReportPage.js").unlink()

        with self.assertRaisesRegex(DriverError, r"needs the file .*ReportPage\.js, which does not exist"):
            self.server_with_reports()
