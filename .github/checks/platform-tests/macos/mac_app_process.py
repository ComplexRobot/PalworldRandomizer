from driver.clock import Clock
from driver.error_log import ErrorLog
from driver.launched_desktop_app import START_SECONDS, LaunchedDesktopApp
from driver.launched_process import LaunchedProcess
from driver.point import Point
from driver.rectangle import Rectangle
from driver.synchronizer import wait_until
from macos.accessibility_attributes import FULL_SCREEN_BUTTON, ZOOM_BUTTON
from macos.app_window import AppWindow

FRONT_LIMIT_SECONDS = 10
# The subroles of the green button, the second one in full screen and while Option is down.
GREEN_BUTTON = (FULL_SCREEN_BUTTON, ZOOM_BUTTON)


# The published desktop app on macOS. A start launches the executable, waits until its standard window is open and
# asks the system to bring the app to the front until it is there.
class MacAppProcess(LaunchedDesktopApp):
    # Runs the process as LaunchedDesktopApp does and finds its window.
    def __init__(self, process: LaunchedProcess, window: AppWindow, error_log: ErrorLog, clock: Clock) -> None:
        super().__init__(process, error_log, clock)
        self._window = window

    # AppProcess: starts the app and waits for its window in the foreground. Fails when the app exits first, when no
    # window opens within START_SECONDS and when it is not in the foreground FRONT_LIMIT_SECONDS later.
    def start(self) -> None:
        self.launch()
        wait_until(self._clock, "start the app", "a standard window", self._has_window, bool, START_SECONDS,
            self._process.require_running)
        wait_until(self._clock, "bring the app to the front", "its window in the foreground", self._bring_to_front,
            lambda state: state[0], FRONT_LIMIT_SECONDS, self._process.require_running)

    # RunningOwner: fails once the process ended.
    def require_running(self) -> None:
        self._process.require_running()

    # Gives the app's window the bounds.
    def place_window(self, bounds: Rectangle) -> None:
        self._window.set_bounds(bounds)

    # Whether a click at the point on the screen reaches the green button of the window.
    def has_green_button_at(self, point: Point) -> bool:
        return self._window.subrole_at(point) in GREEN_BUTTON

    # DesktopApp: minimizes the app's window to the Dock.
    def minimize(self) -> None:
        self._window.set_minimized(True)

    # DesktopApp: shows the app's minimized window again, in front of the windows of other apps.
    def restore(self) -> None:
        self._window.set_minimized(False)
        self._window.activate()

    # Whether the app has a standard window. Fails the step while it has none.
    def _has_window(self) -> bool:
        with self._window.element():
            return True

    # Whether the app's window is in the foreground, and what the system reports about it. Asks the system to bring the
    # app to the front when it is not there.
    def _bring_to_front(self) -> tuple[bool, str]:
        with self._window.element() as window:
            in_front, focus = self._window.read_focus(window)

        if not in_front:
            self._window.activate()

        return in_front, focus
