from driver.driver_error import DriverError
from driver.rectangle import Rectangle
from linux.x_server import XServer

CLIENT_LIST = "_NET_CLIENT_LIST"
PROCESS_ID = "_NET_WM_PID"

# The property that names the window with the keys, and the message that asks for them.
ACTIVE_WINDOW = "_NET_ACTIVE_WINDOW"

# The value that tells the window manager that a message comes from a taskbar.
FROM_TASKBAR = 2

# The messages with which a taskbar asks the window manager to minimize a window and to show it again, each with its
# value: the state of a minimized window, and that the message comes from a taskbar.
MINIMIZE = ("WM_CHANGE_STATE", 3)
RESTORE = (ACTIVE_WINDOW, FROM_TASKBAR)

# The property that holds the states of a window, which is also the message that changes them, the states of a maximized
# window, and the value of the message that ends them.
STATE = "_NET_WM_STATE"
MAXIMIZED = ("_NET_WM_STATE_MAXIMIZED_VERT", "_NET_WM_STATE_MAXIMIZED_HORZ")
REMOVE = 0


# Finds the top-level windows of a process among the windows the window manager manages, by the process id that the
# process writes on each of its windows, and asks the window manager to minimize them, to show them again and to place
# them.
class AppWindows:
    # Reads from the X server and sends the messages through it.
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

    # Asks the window manager to minimize the one managed window of the process.
    def minimize(self, process_id: int) -> None:
        self._ask(MINIMIZE, self.only_window(process_id))

    # Asks the window manager to show the one managed window of the process again, in front of the others.
    def restore(self, process_id: int) -> None:
        self.bring_to_front(self.only_window(process_id))

    # Asks the window manager to show the window in front of the others and to give it the keys.
    def bring_to_front(self, window: int) -> None:
        self._ask(RESTORE, window)

    # Gives the one managed window of the process the bounds. A maximized one takes none, so it leaves that state first.
    def place(self, process_id: int, bounds: Rectangle) -> None:
        window = self.only_window(process_id)
        self._server.ask_manager(STATE, window, REMOVE, *map(self._server.atom, MAXIMIZED), FROM_TASKBAR)
        self._server.place(window, bounds)

    # Sends the window manager the message with its value about the window.
    def _ask(self, message: tuple[str, int], window: int) -> None:
        name, value = message
        self._server.ask_manager(name, window, value)
