from browsers.browser_driver import BrowserDriver
from browsers.browser_target import BrowserTarget, browser_target
from browsers.planted_files import PLANT_PATH
from browsers.reporting_handler import REPORT_FOLDER
from driver.control import Control
from driver.control_reader import ControlReader
from fakes.fake_browser_launcher import FakeBrowserLauncher
from fakes.fake_camera import FakeCamera
from fakes.fake_publication import FakePublication, request
from fakes.fake_target import FakeTarget


# A browser on fakes that shows a small publication, which the real test server serves. Its page is what a test loads
# and sends in the place of the app.
class FakeBrowser:
    # Builds the browser, whose window holds the controls below the root.
    def __init__(self, root: Control) -> None:
        self.files = FakePublication()
        self.fake = FakeTarget()
        self.fake.control_reader.root = root
        self.launcher = FakeBrowserLauncher(self.fake.events)
        self.address = ""

    # The target of the browser, with the further arguments of browser_target. Reads the controls of the window through
    # the reader, by default that of the fake target.
    def target(self, window_controls: ControlReader | None = None, **options: object) -> BrowserTarget:
        driver = BrowserDriver(self.launcher, self.fake.input_device, self.fake.window_reader,
            window_controls or self.fake.control_reader, FakeCamera(self.fake.events), lambda: "1 browser tab",
            frozenset(), lambda bounds: None)
        return browser_target(driver, self.fake.clock, self.files.publication, self.files.scripts, **options)

    # Goes from the page at the address, which has the browser remember the game files, to that of the app.
    def go_to_app(self, address: str) -> None:
        self.address = address.removesuffix(PLANT_PATH)

    # Sends the server a message of the page's report script, and returns the status of the answer.
    def send(self, message: str) -> int:
        return request(f"{self.address}{REPORT_FOLDER}reports", message)[0]
