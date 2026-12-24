from collections.abc import Callable, Mapping

from driver.app_process import AppProcess
from driver.clock import Clock
from driver.driver_error import DriverError
from driver.point import Point
from driver.rectangle import Rectangle
from driver.step_failure import StepFailure
from macos.app_window import AppWindow
from macos.error_log import ErrorLog
from macos.launched_process import LaunchedProcess
from macos.no_answer import NoAnswer

OUTPUT_NAME = "app"
OPEN_LIMIT_SECONDS = 60
FRONT_LIMIT_SECONDS = 10
POLL_SECONDS = 0.2
# The subroles of the green button, the second one in full screen and while Option is down.
GREEN_BUTTON = ("AXFullScreenButton", "AXZoomButton")


# The published desktop app on macOS. A start launches the executable, waits until its standard window is open and
# asks the system to bring the app to the front until it is there. Its uncaught errors are the entries it adds to its
# error log after the start.
class DesktopApp(AppProcess):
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
        self._wait("open a standard window", OPEN_LIMIT_SECONDS, self._has_window, lambda: "no standard window")
        self._wait("come to the foreground", FRONT_LIMIT_SECONDS, self._brought_to_front, self._describe_focus)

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

    # Waits until the condition holds, failing once the app exited or limit_seconds of real time passed, then with
    # what describe reports.
    def _wait(self, step: str, limit_seconds: float, condition: Callable[[], bool],
        describe: Callable[[], str]) -> None:
        deadline = self._clock.now() + limit_seconds

        while True:
            exit_code = self._process.exit_code()

            if exit_code is not None:
                raise DriverError(f"the app exited with code {exit_code} before it could {step}")

            if condition():
                return

            if self._clock.now() >= deadline:
                raise DriverError(f"the app did not {step} within {limit_seconds} seconds: {describe()}")

            self._clock.sleep(POLL_SECONDS)

    # Whether the app has a standard window.
    def _has_window(self) -> bool:
        try:
            with self._window.element():
                return True
        except StepFailure:
            return False

    # Whether the app's window is in the foreground, asking the system to bring it there when it is not. False while
    # the app gives no answer.
    def _brought_to_front(self) -> bool:
        try:
            with self._window.element() as window:
                in_front = self._window.is_foreground(window)

            if not in_front:
                self._window.activate()

            return in_front
        except NoAnswer:
            return False

    # What the system reports about the focus of the app's window.
    def _describe_focus(self) -> str:
        with self._window.element() as window:
            return self._window.describe_focus(window)
