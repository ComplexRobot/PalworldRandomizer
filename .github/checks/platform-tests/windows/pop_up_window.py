import threading

from driver.driver_error import DriverError
from driver.rectangle import Rectangle
from windows import win32

WINDOW_CLASS = "PalworldRandomizerTestWindow"
THREAD_LIMIT_SECONDS = 5


# A window of the test process at the bounds, top-most and off the taskbar, that can take the foreground from the app.
# A thread of its own handles its messages, so that the system can activate it while the test waits.
class PopUpWindow:
    # Places the window at the bounds.
    def __init__(self, bounds: Rectangle) -> None:
        self._bounds = bounds
        self._handle = 0
        self._thread_id = 0
        self._failure: DriverError | None = None
        self._shown = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)

    # The window's handle.
    @property
    def handle(self) -> int:
        return self._handle

    # Shows the window. Fails when its thread could not show it within the wait.
    def show(self) -> None:
        self._thread.start()

        if not self._shown.wait(THREAD_LIMIT_SECONDS):
            raise DriverError(f"the test window was not shown within {THREAD_LIMIT_SECONDS} seconds")

        if self._failure is not None:
            raise self._failure

    # Closes the window, also one that showed only after show gave up, and waits for its thread to end. Fails when the
    # thread still runs after the wait or failed.
    def close(self) -> None:
        if self._handle:
            win32.post_close(self._handle)

        if self._thread.is_alive():
            win32.post_quit(self._thread_id)

        self._thread.join(THREAD_LIMIT_SECONDS)

        if self._thread.is_alive():
            raise DriverError(f"the test window's thread still ran {THREAD_LIMIT_SECONDS} seconds after its close")

        if self._failure is not None:
            raise self._failure

    # Registers the window's class, shows the window, handles its messages until it is told to quit, and removes the
    # class again.
    def _run(self) -> None:
        self._thread_id = win32.current_thread_id()

        try:
            win32.register_window_class(WINDOW_CLASS)

            try:
                self._handle = win32.create_pop_up_window(WINDOW_CLASS, self._bounds)
                self._shown.set()
                win32.run_messages()
            finally:
                win32.unregister_window_class(WINDOW_CLASS)
        except DriverError as error:
            self._failure = error
        finally:
            self._shown.set()
