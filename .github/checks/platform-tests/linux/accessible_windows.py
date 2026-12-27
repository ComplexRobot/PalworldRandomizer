from collections.abc import Iterator

from driver.control_left_error import ControlLeftError
from driver.driver_error import DriverError
from driver.no_window_error import NoWindowError
from driver.transient_error import TransientError
from linux.atspi import Atspi, GLib
from linux.bus_calls import bus_call, control_call

DESKTOP = 0


# Finds the windows of a process on the AT-SPI accessibility bus: the controls of one role right below the application,
# such as the frames, which hold each of its top-level windows, not counting its pop-ups. Each read asks the process
# itself, because atspi.py turns off the cache, so that a read never returns a state that has changed since.
class AccessibleWindows:
    # Finds the windows of the role, such as the messages of GTK, which have the role of an alert.
    def __init__(self, role: Atspi.Role = Atspi.Role.FRAME) -> None:
        self._role = role

    # The windows of the process, in the order the process lists them, without the frame in which Chrome lists the open
    # choices of a dropdown. Empty while it has none on the bus.
    def of_process(self, process_id: int) -> list[Atspi.Accessible]:
        with bus_call(f"list the windows of process {process_id} on the accessibility bus"):
            return [window for application in self._applications(process_id)
                for window in children(application) if window.get_role() == self._role and not _holds_choices(window)]

    # The one window of the process. Fails with a NoWindowError when it has none on the bus, and with a DriverError when
    # it has more than one.
    def only_window(self, process_id: int) -> Atspi.Accessible:
        windows = self.of_process(process_id)

        if not windows:
            raise NoWindowError(f"process {process_id} has no window of {self._role} on the accessibility bus")

        if len(windows) > 1:
            raise DriverError(f"process {process_id} has {len(windows)} windows of {self._role} on the accessibility "
                "bus, not one")

        return windows[0]

    # Whether the process has exactly one window on the bus. False when a control left the bus during the search, which
    # then tells no number of windows.
    def has_one(self, process_id: int) -> bool:
        try:
            return len(self.of_process(process_id)) == 1
        except ControlLeftError:
            return False

    # The applications on the bus that belong to the process. Skips an application that left the bus during the search.
    def _applications(self, process_id: int) -> Iterator[Atspi.Accessible]:
        desktop = Atspi.get_desktop(DESKTOP)
        desktop.clear_cache()

        for application in children(desktop):
            try:
                belongs = application.get_process_id() == process_id
            except GLib.Error:
                continue

            if belongs:
                yield application


# Whether the window is the frame that Chrome lists while the choices of a dropdown are open. It alone has no name.
def _holds_choices(window: Atspi.Accessible) -> bool:
    return window.get_role() == Atspi.Role.FRAME and not window.get_name()


# The children of the accessible in their order, without any that left the bus during the read. Fails when the
# accessible itself left or its app does not tell their number in time, for which libatspi gives -1 without an error.
def children(accessible: Atspi.Accessible) -> list[Atspi.Accessible]:
    count = accessible.get_child_count()

    if count < 0:
        _require_answer(accessible)
        raise TransientError("the app gave no answer when asked how many controls one of its controls holds")

    found = (_child(accessible, index) for index in range(count))
    return [child for child in found if child is not None]


# The child of the accessible at the index, or None when no child is there any more. libatspi also gives None for a lost
# answer, without its error, so None counts only once the app answers again.
def _child(accessible: Atspi.Accessible, index: int) -> Atspi.Accessible | None:
    child = accessible.get_child_at_index(index)

    if child is None:
        _require_answer(accessible)
        child = accessible.get_child_at_index(index)

    return child


# Asks for the role of the accessible, whose error libatspi keeps. Fails with a ControlLeftError when the accessible has
# left the bus and with a TransientError when its app gives no answer in time.
def _require_answer(accessible: Atspi.Accessible) -> None:
    with control_call("ask whether a control is still there", accessible):
        accessible.get_role()
