from collections.abc import Mapping

from driver.clock import Clock
from driver.desktop_app import DesktopApp
from driver.driver_error import DriverError
from driver.error_log import ErrorLog
from driver.point import Point
from driver.rectangle import Rectangle
from driver.step_failure import StepFailure
from driver.synchronizer import wait_until
from macos.app_window import AppWindow
from macos.launched_process import LaunchedProcess
from macos.no_answer import NoAnswer

OUTPUT_NAME = "app"
OPEN_LIMIT_SECONDS = 60
FRONT_LIMIT_SECONDS = 10
# The subroles of the green button, the second one in full screen and while Option is down.
GREEN_BUTTON = ("AXFullScreenButton", "AXZoomButton")


# The published desktop app on macOS. A start launches the executable, waits until its standard window is open and
# asks the system to bring the app to the front until it is there. Its uncaught errors are the entries it adds to its
# error log after the start.
class MacAppProcess(DesktopApp):
    # Runs the process, finds its window, reads the error log and waits on the clock.
    def __init__(self, process: LaunchedProcess, window: AppWindow, error_log: ErrorLog, clock: Clock) -> None:
        self._process = process
        self._window = window
        self._error_log = error_log
        self._clock = clock
        self._started = False

    # Starts the app without waiting for its window.
    def launch(self) -> None:
        self._error_log.mark()
        self._process.start()
        self._started = True

    # Starts the app and waits for its window in the foreground. Fails when the app exits first, when no window
    # opens within OPEN_LIMIT_SECONDS and when it is not in the foreground FRONT_LIMIT_SECONDS later.
    def start(self) -> None:
        self.launch()
        wait_until(self._clock, "start the app", "a standard window", self._has_window, bool, OPEN_LIMIT_SECONDS,
            self._require_running)
        wait_until(self._clock, "bring the app to the front", "its window in the foreground", self._bring_to_front,
            lambda state: state[0], FRONT_LIMIT_SECONDS, self._require_running)

    # Whether the app still runs.
    def is_running(self) -> bool:
        return self._started and self._process.exit_code() is None

    # The entries the app added to its error log since its start.
    def new_errors(self) -> tuple[str, ...]:
        return self._error_log.new_entries()

    # The app's output.
    def logs(self) -> Mapping[str, str]:
        return {OUTPUT_NAME: self._process.output()}

    # Gives the app's window the bounds.
    def place_window(self, bounds: Rectangle) -> None:
        self._window.set_bounds(bounds)

    # Whether a click at the point on the screen reaches the green button of the window.
    def has_green_button_at(self, point: Point) -> bool:
        return self._window.subrole_at(point) in GREEN_BUTTON

    # Minimizes the app's window to the Dock.
    def minimize(self) -> None:
        self._window.set_minimized(True)

    # Shows the app's minimized window again, in front of the windows of other apps.
    def restore(self) -> None:
        self._window.set_minimized(False)
        self._window.activate()

    # Stops the app.
    def stop(self) -> None:
        self._process.stop()

    # Whether the app has a standard window.
    def _has_window(self) -> bool:
        try:
            with self._window.element():
                return True
        except StepFailure:
            return False

    # Whether the app's window is in the foreground, and what the system reports about it. Asks the system to bring the
    # app to the front when it is not there.
    def _bring_to_front(self) -> tuple[bool, str]:
        try:
            with self._window.element() as window:
                in_front = self._window.is_foreground(window)
                focus = self._window.describe_focus(window)

            if not in_front:
                self._window.activate()

            return in_front, focus
        except NoAnswer as silence:
            return False, f"{silence}"

    # Fails once the app exited, naming its exit code.
    def _require_running(self) -> None:
        exit_code = self._process.exit_code()

        if exit_code is not None:
            raise DriverError(f"the app exited with code {exit_code} during its start")
