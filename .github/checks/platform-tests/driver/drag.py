from collections.abc import Callable
from math import ceil

from driver.clock import Clock
from driver.input_actions import InputActions
from driver.point import Point

# The least steps of a drag, the most pixels of one step and the seconds after each. Mutter ignores the drag of an edge
# once the pointer is 64 pixels away before it takes hold.
LEAST_STEPS = 4
LONGEST_STEP = 40
STEP_SECONDS = 0.05


# Presses the left button of the actions at the point, holds it there for a time on the clock, moves the pointer by the
# distances in steps, lets it rest and releases the button. Calls after_first_step, if given, before the second step.
# The last step is one pixel long, because Chrome on Linux takes a drop only when the pointer has moved over the element
# below it once more after it came there.
def drag(actions: InputActions, clock: Clock, start: Point, right: float, down: float, hold: float,
    rest: float, after_first_step: Callable[[], None] | None = None) -> None:
    length = max(abs(right), abs(down), 1)
    steps = max(LEAST_STEPS, ceil(length / LONGEST_STEP))
    actions.press(start)
    clock.sleep(hold)

    for number, share in enumerate((*(step / steps for step in range(1, steps)), 1 - 1 / length, 1)):
        actions.move(Point(start.left + right * share, start.top + down * share))
        clock.sleep(STEP_SECONDS)

        if number == 0 and after_first_step is not None:
            after_first_step()

    clock.sleep(rest)
    actions.release()
