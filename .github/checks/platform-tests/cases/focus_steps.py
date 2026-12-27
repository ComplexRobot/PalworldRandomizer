from collections.abc import Callable
from dataclasses import replace

from cases.case_context import CaseContext
from cases.shortcut import Chord, chord_text
from driver.control import Control
from driver.step_failure import StepFailure


# The controls with the keys, without those that they hold, which would fill the message of a failed step.
def with_keys(context: CaseContext) -> list[Control]:
    return [replace(control, children=()) for control in context.locators().focused()]


# Presses the keys again and again, each time once the last press moved the keyboard focus, until a control that accept
# takes has it, and returns this control. Fails the step after most_presses without one.
def go_to(context: CaseContext, keys: Chord, target: str, accept: Callable[[Control], bool],
    most_presses: int) -> Control:
    step = f"press {chord_text(keys)} until {target} has the keys"
    focused = with_keys(context)

    for _ in range(most_presses):
        before = focused
        context.actions.press_keys(*keys)
        focused = context.wait(step, "one other control with the keys after each press", lambda: with_keys(context),
            lambda controls: len(controls) == 1 and controls != before)

        if accept(focused[0]):
            return focused[0]

    raise StepFailure(step, f"it to have them after at most {most_presses} presses", f"{focused}")
