from collections.abc import Iterator
from contextlib import contextmanager

from driver.control_left_error import ControlLeftError
from driver.driver_error import DriverError
from linux.atspi import Atspi, GLib

DESKTOP = 0
LEFT_ERROR = ("atspi_error", 0)


# Finds the window frames of a process on the AT-SPI accessibility bus: the controls that hold each of its top-level
# windows, not counting its pop-ups. Each read asks the process itself, because atspi.py turns off the cache, so that a
# read never returns a state that has changed since.
class AccessibleFrames:
    # The frames of the process, in the order the process lists them. Empty while it has none on the bus.
    def of_process(self, process_id: int) -> list[Atspi.Accessible]:
        with atspi_call(f"list the frames of process {process_id} on the accessibility bus"):
            return [frame for application in self._applications(process_id)
                for frame in children(application) if frame.get_role() == Atspi.Role.FRAME]

    # The one frame of the process. Fails when it has none or more than one on the bus.
    def only_frame(self, process_id: int) -> Atspi.Accessible:
        frames = self.of_process(process_id)

        if len(frames) != 1:
            raise DriverError(f"expected one frame of process {process_id} on the accessibility bus, found "
                f"{len(frames)}")

        return frames[0]

    # Whether the process has exactly one frame on the bus.
    def has_one(self, process_id: int) -> bool:
        return len(self.of_process(process_id)) == 1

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


# The children of the accessible in their order, without any that left the bus during the read.
def children(accessible: Atspi.Accessible) -> list[Atspi.Accessible]:
    found = (accessible.get_child_at_index(index) for index in range(accessible.get_child_count()))
    return [child for child in found if child is not None]


# Turns an error of the accessibility bus during the block into a DriverError that names the call, and the error that
# libatspi gives for a control that its app no longer has into a ControlLeftError.
@contextmanager
def atspi_call(call: str) -> Iterator[None]:
    try:
        yield
    except GLib.Error as error:
        kind = ControlLeftError if (error.domain, error.code) == LEFT_ERROR else DriverError
        raise kind(f"{call}: {error.message}") from error
