import subprocess
import threading

from cases.other_window import OtherWindow
from driver.clock import Clock
from driver.driver_error import DriverError
from driver.rectangle import Rectangle
from macos.accessibility import Accessibility
from macos.accessibility_attributes import FRONTMOST
from macos.core_foundation import CoreFoundation

START_SECONDS = 30
READY = "ready"

# Shows a window without a title bar above all others and says so. Its arguments are the window's left, top, width and
# height in points from the top left corner of the main screen. The first five names hold numbers of AppKit: an app that
# shows no icon in the Dock, a window without a frame, which draws into a buffer, the level above the usual windows and
# the encoding UTF-8.
PROGRAM = r"""
ObjC.import("AppKit");
const accessoryApp = 1;
const withoutFrame = 0;
const buffered = 2;
const floatingLevel = 3;
const utf8 = 4;
function run(place) {
    const [left, top, width, height] = place.map(Number);
    const app = $.NSApplication.sharedApplication;
    app.setActivationPolicy(accessoryApp);
    const screenHeight = $.NSScreen.screens.objectAtIndex(0).frame.size.height;
    const area = $.NSMakeRect(left, screenHeight - top - height, width, height);
    const panel = $.NSWindow.alloc.initWithContentRectStyleMaskBackingDefer(area, withoutFrame, buffered, false);
    panel.setLevel(floatingLevel);
    panel.orderFrontRegardless;
    $.NSFileHandle.fileHandleWithStandardOutput.writeData($("ready\n").dataUsingEncoding(utf8));
    app.run;
}
"""


# Another app's window for the cases: one of the script runner of macOS, opened over the area and then brought to the
# foreground.
class MacOtherWindow(OtherWindow):
    # Starts with no window open.
    def __init__(self) -> None:
        self._process: subprocess.Popen[str] | None = None

    # OtherWindow: fails with DriverError when the window does not show within START_SECONDS.
    def open_over(self, area: Rectangle) -> None:
        place = [str(round(number)) for number in (area.left, area.top, area.width, area.height)]
        self._process = subprocess.Popen(["osascript", "-l", "JavaScript", "-e", PROGRAM, *place], text=True,
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        limit = threading.Timer(START_SECONDS, self._process.kill)
        limit.start()
        written = self._process.stdout.readline()
        limit.cancel()

        if written.strip() != READY:
            self.close()
            raise DriverError(f"the other window did not show: {written}")

        accessibility = Accessibility(CoreFoundation(), Clock())

        with accessibility.application(self._process.pid) as application:
            accessibility.set_boolean(application, FRONTMOST, True)

    # OtherWindow: ends the program with its window.
    def close(self) -> None:
        process = self._process
        self._process = None

        if process is not None:
            process.kill()
            process.communicate()
