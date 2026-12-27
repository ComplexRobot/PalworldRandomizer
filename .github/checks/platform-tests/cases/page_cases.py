from collections.abc import Callable

from cases.case import Case
from cases.case_context import FIRST_TAB, CaseContext
from cases.contents_state import ContentsState
from cases.page_contents import PageContents
from cases.target_profile import TargetProfile
from driver.key import Key

# The selector of the page of each tab, of which only that of the selected tab shows.
PAGE = ".page"

# The label of the text box that the cases bring into a page, the text that they type into it and the end of that text,
# which they select.
CONTENTS = "Text box of the tests"
TYPED_WORDS = "one two"
SELECTED_WORD = "two"

# How many notches the wheel turns to scroll the box.
WHEEL_NOTCHES = 3


# The page of a tab keeps the typed text, the selected text, the scroll position of a box inside it and the focus while
# the user is in another tab.
def page_keeps_its_contents_in_another_tab(context: CaseContext) -> None:
    contents = context.page_contents("put contents into the page")
    contents.put(PAGE, CONTENTS)
    before = use_contents(context, contents, CONTENTS)
    context.add_tab()
    context.click_tab(FIRST_TAB)
    context.settle("select tab 1 again", f"{before} unchanged", lambda: contents.read(CONTENTS),
        lambda state: state == before)


# Types TYPED_WORDS into the text box of the contents of the name, selects SELECTED_WORD in it and scrolls the box, all
# with real input, and returns the state of the contents once the box is at rest.
def use_contents(context: CaseContext, contents: PageContents, name: str) -> ContentsState:
    # Waits until the step has brought the contents into a state that accept takes.
    def wait(step: str, expected: str, accept: Callable[[ContentsState], bool]) -> None:
        context.wait(step, expected, lambda: contents.read(name), accept)

    text_box = context.wait("find the text box of the contents", "the text box with a place on the screen",
        lambda: context.locators().text_box(name).bounds, lambda bounds: bounds.width > 0).center
    context.actions.click(text_box)
    wait("click the text box", "the text box with the focus", lambda state: state.focused == name)
    context.actions.type_text(TYPED_WORDS)
    wait(f"type {TYPED_WORDS!r}", f"the text {TYPED_WORDS!r}", lambda state: state.text == TYPED_WORDS)

    for _ in SELECTED_WORD:
        context.actions.press_keys(Key.SHIFT, Key.LEFT)

    wait("press Shift+Left", f"{SELECTED_WORD!r} selected", lambda state: state.selected == SELECTED_WORD)
    context.actions.turn_wheel(text_box, WHEEL_NOTCHES)
    _, at_rest = context.wait("turn the wheel", "the box scrolled down and at rest",
        lambda: (contents.read(name), contents.read(name)),
        lambda states: states[0] == states[1] and states[0].down > 0)
    return at_rest


# The cases of the pages on the target. The driver of the desktop app brings no contents into its page.
def page_cases(profile: TargetProfile) -> tuple[Case, ...]:
    if profile.is_desktop:
        return ()

    return (Case("A page keeps its text, selection, scroll position and focus in another tab",
        page_keeps_its_contents_in_another_tab),)
