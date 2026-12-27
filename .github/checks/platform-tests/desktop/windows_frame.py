from collections.abc import Callable

from desktop.drawn_frame import DrawnFrame
from driver.rectangle import Rectangle
from driver.session import Session
from windows.mouse_releases import watch_mouse_releases

# The seconds within which Windows takes two clicks for a double-click.
DOUBLE_CLICK_SECONDS = 0.5


# The frame of Windows, where WebView2 hands the presses on the move area to the system.
class WindowsFrame(DrawnFrame):
    # Reads the free area as DrawnFrame does, and the handle of the app's window with window_handle.
    def __init__(self, free_area: Callable[[], Rectangle], window_handle: Callable[[], int]) -> None:
        super().__init__(free_area)
        self._window_handle = window_handle

    # WindowFrame: sends the second click once WebView2 let go of the mouse after the first one. WebView2 also gives the
    # first click to the page, for which it captures the mouse for less than a millisecond. In that time, Windows
    # ignores the command of a double-click to maximize or restore the window. No hand is that fast, but two clicks in
    # one call are.
    def double_click_move_area(self, session: Session, scale: float) -> None:
        point = self.move_area(session, scale)
        window = self._window_handle()

        with watch_mouse_releases() as released:
            session.actions.click(point)
            session.waits.wait_until("click the move area once", "the web view to let go of the mouse", released,
                lambda handles: any(handle != window for handle in handles), DOUBLE_CLICK_SECONDS)

        session.actions.click(point)
