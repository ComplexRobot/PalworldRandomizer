import re
import subprocess
import time

from driver.clock import Clock
from driver.driver_error import DriverError
from driver.error_log import ErrorLog
from driver.input_device import InputDevice
from driver.launched_desktop_app import START_SECONDS, LaunchedDesktopApp
from driver.launched_process import LaunchedProcess
from driver.mouse_button import MouseButton
from driver.phases import UI_SHOWN
from driver.repeated_event import RepeatedEvent
from driver.synchronizer import wait_until
from windows import win32
from windows.shown_windows import shown_windows, window_titles
from windows.taskbar import taskbar_button

# The class of the window in which Tao, the window library of the desktop host, takes the messages of its threads. The
# system counts it as visible, but it is transparent and off the taskbar.
MESSAGE_WINDOW_CLASS = "Tao Thread Event Target"
FOREGROUND_LIMIT_SECONDS = 5
# The seconds after which Windows is asked again to bring the window to the foreground.
FOREGROUND_REPEAT_SECONDS = 1

# The show commands of Windows that minimize a window, by itself and from a shortcut set to "Run: Minimized".
MINIMIZE = 6
SHORTCUT_MINIMIZED = 7

# The line of the app's output with the milliseconds since 1970 at which the whole UI showed.
UI_SHOWN_TIME = re.compile(rf"^{UI_SHOWN}(\d+)$", re.MULTILINE)


# The published desktop app on Windows. Its start returns once the app's window is shown and in the foreground.
class WindowsAppProcess(LaunchedDesktopApp):
    # Runs the process as LaunchedDesktopApp does and clicks the app in the taskbar with the device.
    def __init__(self, process: LaunchedProcess, error_log: ErrorLog, device: InputDevice, clock: Clock) -> None:
        super().__init__(process, error_log, clock)
        self._device = device

    # Starts the app as a shortcut set to "Run: Minimized" does, without waiting for its window.
    def launch_minimized(self) -> None:
        self._error_log.mark()
        self._process.start(subprocess.STARTUPINFO(dwFlags=subprocess.STARTF_USESHOWWINDOW,
            wShowWindow=SHORTCUT_MINIMIZED))

    # AppProcess: launches the app, waits for its window and brings the window to the foreground. Fails when the app
    # cannot start, exits first or shows no window in time.
    def start(self) -> None:
        self.launch()
        handle = wait_until(self._clock, "start the app", "a window", self._shown_window,
            lambda shown: shown is not None, START_SECONDS)

        request = RepeatedEvent(self._clock, lambda: win32.request_foreground(handle), FOREGROUND_REPEAT_SECONDS)

        # The window in the foreground. Asks Windows for the app's window when that is another one.
        def read_foreground() -> int:
            foreground = win32.foreground_window()

            if foreground != handle:
                request.send()

            return foreground

        wait_until(self._clock, "bring the window to the foreground", f"window {handle} in the foreground",
            read_foreground, lambda foreground: foreground == handle, FOREGROUND_LIMIT_SECONDS,
            self._process.require_running)

    # DesktopApp: asks Windows to minimize the app's window.
    def minimize(self) -> None:
        win32.show_window(self.window_handle(), MINIMIZE)

    # DesktopApp: clicks the app's button in the taskbar, which shows its minimized window in front of the other
    # windows.
    def restore(self) -> None:
        self._device.move_pointer(taskbar_button(win32.window_title(self.window_handle())).bounds.center)
        self._device.click(MouseButton.LEFT, 1)

    # The handle of the app's window. Fails when the app does not run or shows not exactly one window.
    def window_handle(self) -> int:
        handle = self._shown_window()

        if handle is None:
            raise DriverError("the app shows no window")

        return handle

    # What tells a frozen window from a slow one: the seconds since the UI showed, whether the left button is down, and
    # for each window of the app whether its thread is in the loop in which Windows moves and sizes a window, whether
    # Windows counts it as hung, and its place.
    def describe_freeze(self) -> str:
        shown = UI_SHOWN_TIME.findall(self._process.output())
        since = f"{time.time() - int(shown[-1]) / 1000:.1f} seconds ago" if shown else "not yet"
        button = "down" if win32.is_down(win32.LEFT_BUTTON) else "up"
        windows = [f"{win32.window_title(handle)!r}: moving or sizing {win32.is_moving_or_sizing(handle)}, hung "
            f"{win32.is_hung(handle)}, at {win32.frame_bounds(handle)}" for handle in self._handles()]
        return "\n".join([f"The UI showed {since}, and the left button is {button}.", *windows])

    # The handle of the one visible window of the process that no other window owns, None when it shows none. Fails when
    # the process does not run or shows several such windows.
    def _shown_window(self) -> int | None:
        self._process.require_running()
        handles = self._handles()

        if len(handles) > 1:
            raise DriverError(f"the app shows {len(handles)} windows: {window_titles(handles)}")

        return handles[0] if handles else None

    # The handles of the visible windows of the process that no other window owns, without the message window of Tao.
    def _handles(self) -> list[int]:
        return [handle for handle in shown_windows({self.process_id})
            if win32.window_class(handle) != MESSAGE_WINDOW_CLASS]
