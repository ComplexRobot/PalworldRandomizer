from collections.abc import Callable
from typing import TextIO

from driver.clock import Clock
from driver.driver_error import DriverError
from driver.session import Session
from driver.step_failure import StepFailure
from driver.target import Target


# Runs the steps of a check in a session of its name on the target, which waits on the clock. Prints the verdict to the
# output, with what the steps return as seen, and returns whether they passed.
def passes(name: str, target: Target, clock: Clock, output: TextIO, steps: Callable[[Session], str]) -> bool:
    try:
        with Session(name, target, clock, output) as session:
            seen = steps(session)
    except (StepFailure, DriverError) as failure:
        print(f"FAIL {name}: {failure}", file=output)
        return False

    print(f"PASS {name}: {seen}", file=output)
    return True
