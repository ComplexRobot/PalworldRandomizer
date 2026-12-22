from cases.other_window import OtherWindow
from driver.rectangle import Rectangle
from windows import win32
from windows.pop_up_window import PopUpWindow


# Another app's window for the cases: a pop-up window of the test process, which the app does not own, opened over
# the area and then asked to the foreground.
class WindowsOtherWindow(OtherWindow):
    # Starts with no window open.
    def __init__(self) -> None:
        self._window: PopUpWindow | None = None

    # Shows a pop-up window over the area and asks the system to bring it to the foreground.
    def open_over(self, area: Rectangle) -> None:
        window = PopUpWindow(area)
        window.show()
        self._window = window
        win32.request_foreground(window.handle)

    # Closes the pop-up window, when one is open.
    def close(self) -> None:
        window = self._window
        self._window = None

        if window is not None:
            window.close()
