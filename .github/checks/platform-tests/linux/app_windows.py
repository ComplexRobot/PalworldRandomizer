from driver.driver_error import DriverError
from linux.x_server import XServer

CLIENT_LIST = "_NET_CLIENT_LIST"
PROCESS_ID = "_NET_WM_PID"


# Finds the top-level windows of a process among the windows the window manager manages, by the process id that the
# process writes on each of its windows.
class AppWindows:
    # Reads from the X server.
    def __init__(self, server: XServer) -> None:
        self._server = server

    # The ids of the managed windows of the process, in the window manager's order. Empty while it has none. Leaves out
    # a listed window that no longer exists.
    def of_process(self, process_id: int) -> tuple[int, ...]:
        return tuple(window for window in self._server.values(CLIENT_LIST)
            if self._server.values_unless_gone(PROCESS_ID, window) == (process_id,))

    # The id of the one managed window of the process. Fails when it has none or more than one.
    def only_window(self, process_id: int) -> int:
        windows = self.of_process(process_id)

        if len(windows) != 1:
            raise DriverError(f"expected one window of process {process_id} in the window manager's {CLIENT_LIST}, "
                f"found {len(windows)}: {', '.join(f'{window:#x}' for window in windows) or 'none'}")

        return windows[0]

    # Whether the process has exactly one managed window and the X server shows it.
    def shows_one(self, process_id: int) -> bool:
        windows = self.of_process(process_id)
        return len(windows) == 1 and self._server.is_viewable(windows[0])
