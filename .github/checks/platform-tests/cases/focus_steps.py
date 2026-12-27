from collections.abc import Callable
from dataclasses import replace

from cases.case_context import CaseContext
from cases.shortcut import Chord, chord_text
from driver.control import Control
from driver.role import Role
from driver.step_failure import StepFailure


# The controls with the keys, without those that they hold, which would fill the message of a failed step.
def with_keys(context: CaseContext) -> list[Control]:
    return [replace(control, children=()) for control in context.locators().focused()]


# Presses the keys again and again, each time once the last press moved the keyboard focus, until a control that accept
# takes has it. Requires this control to keep the focus, and returns it. Fails the step after most_presses without one.
def go_to(context: CaseContext, keys: Chord, target: str, accept: Callable[[Control], bool],
    most_presses: int) -> Control:
    step = f"press {chord_text(keys)} until {target} has the keys"
    focused = with_keys(context)

    for _ in range(most_presses):
        before = _identities(focused)
        context.actions.press_keys(*keys)
        focused = context.wait(step, "one other control with the keys after each press", lambda: with_keys(context),
            lambda controls: len(controls) == 1 and _identities(controls) != before)

        if accept(focused[0]):
            return _kept_focus(context, step, focused[0])

    raise StepFailure(step, f"it to have them after at most {most_presses} presses", f"{focused}")


# The control with the keys as it is after a hold. Fails the step when the keys leave the reached control. Reads again
# after a read that finds no single control with the keys, because the app can list none for a moment.
def _kept_focus(context: CaseContext, step: str, reached: Control) -> Control:
    control, = context.hold(step, f"the keys still on {reached.name!r}",
        lambda: context.wait(step, "one control with the keys", lambda: with_keys(context),
            lambda controls: len(controls) == 1),
        lambda controls: _identities(controls) == _identities([reached]))
    return control


# What tells the controls apart. The place, the text, the caret and the state of a control can change after it got the
# keys, as when the page scrolls to it. No two controls that follow each other on the ways of the cases share the role
# and the name.
def _identities(controls: list[Control]) -> list[tuple[Role, str]]:
    return [(control.role, control.name) for control in controls]
