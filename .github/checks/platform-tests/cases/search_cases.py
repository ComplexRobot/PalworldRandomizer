from cases.case import Case
from cases.case_context import CaseContext
from cases.headless_tests import headless_tests
from cases.shortcut import Shortcut
from cases.shortcut_action import ShortcutAction
from cases.shortcuts import shortcuts
from cases.target_profile import TargetProfile
from driver.key import Key
from driver.step_failure import StepFailure

# The text that the caret cases type, two words.
TWO_WORDS = "alpha beta"

# The caret's place inside the first word, from which the word move to the right is made.
INSIDE_FIRST_WORD = 2


# Typed text goes into the search box at its caret, and the caret follows it.
def typing_goes_into_the_search_box(context: CaseContext) -> None:
    context.type_in_search("pal")


# The case of moving the caret by a word with the two shortcuts: from the end the caret goes to the start of the last
# word, and from inside the first word to its end, and text typed there lands at those places. Each shortcut starts
# from a place of its own, so that a browser that kept the first leaves the second pressed and judged.
def _word_moves_case(left: Shortcut, right: Shortcut) -> Case:
    # Types two words, and presses each shortcut from its own place.
    def run(context: CaseContext) -> None:
        context.type_in_search(TWO_WORDS)
        _press_and_wait_for_caret(context, left, TWO_WORDS.index("beta"))
        context.type_in_search("x")
        _move_caret_left_to(context, INSIDE_FIRST_WORD)
        _press_and_wait_for_caret(context, right, len("alpha"))
        context.type_in_search("y")

    return Case(f"{left.text} and {right.text} move the caret by a word", run)


# Presses the shortcut in the focused search box, and when the app received it requires the caret at the place with
# the text unchanged.
def _press_and_wait_for_caret(context: CaseContext, shortcut: Shortcut, caret: int) -> None:
    value = context.snapshot().search_value

    if context.press_shortcut(shortcut.chord, headless_tests(context.profile.operating_system, shortcut.action)):
        context.settle(f"press {shortcut.text}", f"{value!r} with the caret at {caret}", context.snapshot,
            lambda snapshot: (snapshot.search_value, snapshot.caret) == (value, caret))


# Presses Left in the focused search box until the caret is at the place, and requires it there with the text
# unchanged. No browser keeps a plain Left in a text box, so the press is not measured.
def _move_caret_left_to(context: CaseContext, place: int) -> None:
    before = context.snapshot()

    if before.caret is None:
        raise StepFailure("move the caret", "the search box's caret", "no caret")

    for _ in range(before.caret - place):
        context.actions.press_keys(Key.LEFT)

    context.wait(f"press Left to the place {place}", f"{before.search_value!r} with the caret at {place}",
        context.snapshot, lambda snapshot: (snapshot.search_value, snapshot.caret) == (before.search_value, place))


# The cases of the search box and its caret on the target: typing everywhere, and the word moves where the system has
# shortcuts for them (the Mac's Option+Left and Option+Right).
def search_cases(profile: TargetProfile) -> tuple[Case, ...]:
    by_action = {shortcut.action: shortcut for shortcut in shortcuts(profile.operating_system)}
    left = by_action.get(ShortcutAction.MOVE_WORD_LEFT)
    right = by_action.get(ShortcutAction.MOVE_WORD_RIGHT)
    word_moves = () if left is None or right is None else (_word_moves_case(left, right),)
    return (Case("Typed text goes into the search box", typing_goes_into_the_search_box),) + word_moves
