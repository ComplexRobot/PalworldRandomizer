from collections.abc import Callable

from cases.case_context import FIRST_TAB, CaseContext
from cases.contents_state import ContentsState
from cases.page_contents import PageContents
from driver.key import Key
from driver.point import Point

# The selector of the page of each tab, of which only that of the selected tab shows while no tab is docked.
PAGE = ".page"

# The label of the text box that the cases bring into a page, the text that they type into it and the end of that text,
# which they select.
CONTENTS = "Text box of the tests"
TYPED_WORDS = "one two"
SELECTED_WORD = "two"

# How many notches the wheel turns to scroll the box.
WHEEL_NOTCHES = 3


# Waits until the text box of the contents of the name has a place on the screen, and returns its middle.
def find_contents(context: CaseContext, name: str) -> Point:
    return context.wait("find the text box of the contents", "the text box with a place on the screen",
        lambda: context.locators().text_box(name).bounds, lambda bounds: bounds.width > 0).center


# Puts contents of the name into the element that the selector finds, types TYPED_WORDS into their text box, selects
# SELECTED_WORD in it and scrolls the box, the last three with real input. Returns the state of the contents once the
# box is at rest.
def use_new_contents(context: CaseContext, contents: PageContents, selector: str, name: str) -> ContentsState:
    # Waits until the step has brought the contents into a state that accept takes.
    def wait(step: str, expected: str, accept: Callable[[ContentsState], bool]) -> None:
        context.wait(step, expected, lambda: contents.read(name), accept)

    contents.put(selector, name)
    text_box = find_contents(context, name)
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


# Prepares the tabs, selects the first one and uses new contents in its page. Returns what reads the contents, and their
# state.
def use_contents_in_first_tab(context: CaseContext) -> tuple[PageContents, ContentsState]:
    context.prepare_tabs()
    context.click_tab(FIRST_TAB)
    contents = context.page_contents("put contents into the page of tab 1")
    return contents, use_new_contents(context, contents, PAGE, CONTENTS)


# Requires that the step leaves the contents of the name CONTENTS as they were before.
def wait_unchanged(context: CaseContext, contents: PageContents, step: str, before: ContentsState) -> None:
    context.settle(step, "the contents unchanged", lambda: contents.read(CONTENTS), lambda state: state == before)
