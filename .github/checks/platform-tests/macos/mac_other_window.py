import subprocess
import threading

from cases.other_window import OtherWindow
from driver.clock import Clock
from driver.driver_error import DriverError
from driver.rectangle import Rectangle
from driver.synchronizer import wait_until
from macos.accessibility import Accessibility
from macos.accessibility_attributes import FRONTMOST
from macos.script_runner import SCRIPT_RUNNER

START_SECONDS = 30
# The seconds after which macOS is asked again to bring the app of the window to the front.
FRONT_REPEAT_SECONDS = 0.5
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
    # Starts with no window open. Waits on the clock and brings the window to the front through the accessibility calls.
    def __init__(self, clock: Clock, accessibility: Accessibility) -> None:
        self._clock = clock
        self._accessibility = accessibility
        self._process: subprocess.Popen[str] | None = None

    # OtherWindow: fails with DriverError when the window does not show within START_SECONDS, and fails the step when
    # its app is not in front by then.
    def open_over(self, area: Rectangle) -> None:
        started = self._clock.now()
        place = [str(round(number)) for number in (area.left, area.top, area.width, area.height)]
        self._process = subprocess.Popen([*SCRIPT_RUNNER, PROGRAM, *place], text=True,
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        limit = threading.Timer(START_SECONDS, self._process.kill)
        limit.start()
        written = self._process.stdout.readline()
        limit.cancel()

        if written.strip() != READY:
            self.close()
            raise DriverError(f"the other window did not show: {written}")

        self._bring_to_front(self._process.pid, round(START_SECONDS - (self._clock.now() - started), 1))

    # OtherWindow: ends the program with its window.
    def close(self) -> None:
        process = self._process
        self._process = None

        if process is not None:
            process.kill()
            process.communicate()

    # Asks macOS to bring the app of the process to the front, and again while it is not there, because an app that has
    # just started may give no answer yet. Fails the step when it is not in front after limit_seconds.
    def _bring_to_front(self, process_id: int, limit_seconds: float) -> None:
        wait_until(self._clock, "bring the other window to the foreground", "its app in front",
            lambda: self._is_in_front(process_id), bool, limit_seconds, pause_seconds=FRONT_REPEAT_SECONDS)

    # Whether the app of the process is in front. Asks for that when it is not.
    def _is_in_front(self, process_id: int) -> bool:
        with self._accessibility.application(process_id) as application:
            with self._accessibility.attributes(application, (FRONTMOST,)) as values:
                in_front = (values or {}).get(FRONTMOST) is True

            if not in_front:
                self._accessibility.set_boolean(application, FRONTMOST, True)

        return in_front
