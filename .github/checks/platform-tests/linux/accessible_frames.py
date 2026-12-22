import re
from collections.abc import Iterator
from contextlib import contextmanager

from driver.control_left_error import ControlLeftError
from driver.driver_error import DriverError
from linux.atspi import Atspi, GLib

DESKTOP = 0
LEFT_ERROR = ("atspi_error", 0)

# The error of libatspi that holds an app's own answer, and the two answers that GDBus, which WebKitGTK answers with,
# gives for a control that left: the first when the call came after the control left, the second when the control left
# while the call waited. It gives the second also for a control that is there and lacks the interface.
ANSWER_ERROR = ("atspi_error", 1)
NO_CONTROL = re.compile("Object does not exist at path ")
NO_INTERFACE = re.compile("No such interface .+ on object at path ")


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

    # Whether the process has exactly one frame on the bus. False when a control left the bus during the search, which
    # then tells no number of frames.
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


# The children of the accessible in their order, without any that left the bus during the read.
def children(accessible: Atspi.Accessible) -> list[Atspi.Accessible]:
    found = (accessible.get_child_at_index(index) for index in range(accessible.get_child_count()))
    return [child for child in found if child is not None]


# Turns an error of the accessibility bus during the block into a DriverError that names the call, and an error that is
# given only for a control that its app no longer has into a ControlLeftError.
@contextmanager
def atspi_call(call: str) -> Iterator[None]:
    try:
        yield
    except GLib.Error as error:
        print(f"TRIAL first error: code {error.code}: {error.message}", flush=True)
        kind = ControlLeftError if _tells_that_control_left(error) else DriverError
        raise kind(f"{call}: {error.message}") from error


# Does what atspi_call does for a block that calls only the control. Turns the answer that the control lacks an
# interface into a ControlLeftError too when the control has left, for which it asks the control's role.
@contextmanager
def control_call(call: str, control: Atspi.Accessible) -> Iterator[None]:
    with atspi_call(call):
        try:
            yield
        except GLib.Error as error:
            print(f"TRIAL first error in a control: code {error.code}: {error.message}", flush=True)

            if _is_answer(error, NO_INTERFACE) and _has_left(control):
                raise ControlLeftError(f"{call}: {error.message}") from error

            raise


# Whether a call of the control fails now because its app no longer has it.
def _has_left(control: Atspi.Accessible) -> bool:
    try:
        role = control.get_role()
    except GLib.Error as error:
        print(f"TRIAL role asked again: code {error.code}: {error.message}", flush=True)
        return _tells_that_control_left(error)

    print(f"TRIAL role asked again: {role}", flush=True)
    return False


# Whether the error is given only for a control that its app no longer has.
def _tells_that_control_left(error: GLib.Error) -> bool:
    return (error.domain, error.code) == LEFT_ERROR or _is_answer(error, NO_CONTROL)


# Whether the error holds an app's own answer that starts as the pattern says.
def _is_answer(error: GLib.Error, pattern: re.Pattern[str]) -> bool:
    return (error.domain, error.code) == ANSWER_ERROR and pattern.match(error.message) is not None
