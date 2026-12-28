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


# The point at the share of the way that leads from the start by the distances.
def point_on_way(start: Point, right: float, down: float, share: float) -> Point:
    return Point(start.left + right * share, start.top + down * share)


# Presses the left button of the actions at the point, holds it there for a time on the clock, moves the pointer by the
# distances in steps, lets it rest and releases the button. Calls after_first_step, if given, before the second step.
# The last step is one pixel long, because Chrome on Linux tells the program of the drag at each move what the page
# answered to the move before, and a refusal ends the drag without a drop. If jump_to is given, the pointer then goes to
# that point in one move, without such a last step, and rests once more before the button is released. Calls
# before_release, if given, while the pointer rests for the last time.
def drag(actions: InputActions, clock: Clock, start: Point, right: float, down: float, hold: float, rest: float,
    after_first_step: Callable[[], None] | None = None, jump_to: Point | None = None,
    before_release: Callable[[], None] | None = None) -> None:
    length = max(abs(right), abs(down), 1)
    steps = max(LEAST_STEPS, ceil(length / LONGEST_STEP))
    actions.press(start)
    clock.sleep(hold)

    for number, share in enumerate((*(step / steps for step in range(1, steps)), 1 - 1 / length, 1)):
        actions.move(point_on_way(start, right, down, share))
        clock.sleep(STEP_SECONDS)

        if number == 0 and after_first_step is not None:
            after_first_step()

    clock.sleep(rest)

    if jump_to is not None:
        actions.move(jump_to)
        clock.sleep(rest)

    if before_release is not None:
        before_release()

    actions.release()
