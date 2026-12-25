import re
from collections.abc import Iterator
from contextlib import contextmanager

from driver.control_left_error import ControlLeftError
from driver.driver_error import DriverError
from linux.atspi import Atspi, GLib

# The error of libatspi for a control that it knows to be gone.
LEFT_ERROR = ("atspi_error", 0)

# The error of libatspi that holds an app's own answer, and the answers for a control that left. GDBus, which WebKitGTK
# answers with, gives two: the first when the call came after the control left, the second when the control left while
# the call waited. It gives the second also for a control that is there and lacks the interface. The bridge of ATK,
# which Chrome and Firefox answer with, gives the other text of NO_CONTROL.
ANSWER_ERROR = ("atspi_error", 1)
NO_CONTROL = re.compile(r"Object does not exist at path |Method .+ could not be processed as object \S+ does not exist")
NO_INTERFACE = re.compile("No such interface .+ on object at path ")


# Turns an error of a message bus during the block into a DriverError that names the call, and an error that is given
# only for a control that its app no longer has into a ControlLeftError.
@contextmanager
def bus_call(call: str) -> Iterator[None]:
    try:
        yield
    except GLib.Error as error:
        kind = ControlLeftError if _tells_that_control_left(error) else DriverError
        raise kind(f"{call}: {error.message}") from error


# Does what bus_call does for a block that calls only the control. Turns the answer that the control lacks an
# interface into a ControlLeftError too when the control has left, for which it asks the control's role.
@contextmanager
def control_call(call: str, control: Atspi.Accessible) -> Iterator[None]:
    with bus_call(call):
        try:
            yield
        except GLib.Error as error:
            if _is_answer(error, NO_INTERFACE) and _has_left(control):
                raise ControlLeftError(f"{call}: {error.message}") from error

            raise


# Whether a call of the control fails now because its app no longer has it.
def _has_left(control: Atspi.Accessible) -> bool:
    try:
        control.get_role()
    except GLib.Error as error:
        return _tells_that_control_left(error)

    return False


# Whether the error is given only for a control that its app no longer has.
def _tells_that_control_left(error: GLib.Error) -> bool:
    return (error.domain, error.code) == LEFT_ERROR or _is_answer(error, NO_CONTROL)


# Whether the error holds an app's own answer that starts as the pattern says.
def _is_answer(error: GLib.Error, pattern: re.Pattern[str]) -> bool:
    return (error.domain, error.code) == ANSWER_ERROR and pattern.match(error.message) is not None
