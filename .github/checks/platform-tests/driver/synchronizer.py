from collections.abc import Callable

from driver.clock import Clock
from driver.step_failure import StepFailure
from driver.transient_error import TransientError

POLL_SECONDS = 0.03


# Runs check, if any, then reads, until accept takes the value read, and returns that value. Fails the step once
# limit_seconds of real time on the clock passed without it, naming the value last read. A read that fails its own step
# or with a TransientError counts as a read of a state that is not there yet. Pauses after each read for pause_seconds.
def wait_until[Value](clock: Clock, step: str, expected: str, read: Callable[[], Value],
    accept: Callable[[Value], bool], limit_seconds: float, check: Callable[[], None] = lambda: None,
    pause_seconds: float = POLL_SECONDS) -> Value:
    deadline = clock.now() + limit_seconds
    observed = "nothing"

    while True:
        check()

        try:
            value = read()
        except StepFailure as unreadable:
            observed = unreadable.observed
        except TransientError as unreadable:
            observed = f"{unreadable}"
        else:
            if accept(value):
                return value

            observed = repr(value)

        if clock.now() >= deadline:
            raise StepFailure(step, f"{expected} within {limit_seconds} seconds", observed)

        clock.sleep(pause_seconds)
