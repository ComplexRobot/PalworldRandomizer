from cases.browser import Browser
from cases.case import Case
from cases.case_context import FIRST_TAB, LAST_TAB, MIDDLE_TAB, TAB_WORDS, CaseContext
from cases.entry_kind import EntryKind
from cases.geometry import point_in
from cases.operating_system import OperatingSystem
from cases.search_cases import TYPED
from cases.strip_entry import StripEntry
from cases.strip_view import StripView
from cases.target_profile import TargetProfile
from cases.window_cases import require_no_window_buttons
from driver.control import Control
from driver.key import Key
from driver.mouse_button import MouseButton
from driver.point import Point

# Where in another tab a drag moves the pointer, as a fraction of that tab's width: past its middle, so that the dragged
# tab goes after it.
PAST_THE_MIDDLE = 0.75

# The kinds of the strip of prepare_tabs after its first tab closed, and after its second one did.
FIRST_TAB_CLOSED = (EntryKind.UNDO_ITEM, EntryKind.TAB, EntryKind.TAB, EntryKind.PLUS)
SECOND_TAB_CLOSED = (EntryKind.TAB, EntryKind.UNDO_ITEM, EntryKind.TAB, EntryKind.PLUS)

# The kinds of the strip of prepare_tabs.
THREE_TABS = (EntryKind.TAB, EntryKind.TAB, EntryKind.TAB, EntryKind.PLUS)

# The row in the menu of a tab that moves it to the right.
MOVE_RIGHT = "Move right"


# The plus adds one tab, after the others, selects it, and its page's search box is empty. No second tab follows. A
# browser page shows no window buttons beside the tabs.
def plus_adds_one_selected_tab(context: CaseContext) -> None:
    require_no_window_buttons(context)
    context.type_in_search(TYPED)
    count = len(context.strip().tabs)
    context.add_tab()
    context.hold("click the plus", f"{count + 1} tabs, the last selected", context.strip,
        lambda strip: (len(strip.tabs), strip.selected_index) == (count + 1, count))


# A middle click on the selected tab closes it and pastes nothing into the search box of the page that shows then,
# although Linux pastes the text marked last on a middle click. The text is marked in the page of the closed tab. A
# middle click into the search box of that page first shows that marked text can be pasted: the key Right ends the
# marking before it, because a paste over the marked text would leave the same text.
def middle_click_on_the_selected_tab_pastes_nothing(context: CaseContext) -> None:
    context.add_tab()
    context.type_in_search(TYPED)
    context.actions.press_keys(Key.CONTROL, "a")
    context.actions.press_keys(Key.RIGHT)
    context.actions.click(context.locators().search_box().bounds.center, MouseButton.MIDDLE)
    context.wait_search_box("middle-click the search box", TYPED * 2, len(TYPED * 2))
    context.actions.press_keys(Key.CONTROL, "a")
    context.middle_click_tab(context.strip().selected_index)
    context.wait_selected("middle-click tab 2", FIRST_TAB, "")


# A click on the X of the selected tab leaves an Undo item in its place and selects the tab to its right. On a Mac, a
# click with Control held leaves the tab open before that.
def close_button_closes_a_tab(context: CaseContext) -> None:
    context.prepare_tabs()
    context.click_tab(MIDDLE_TAB)
    control_click_leaves_the_tab_open(context, MIDDLE_TAB)
    context.actions.click(context.strip().tab(MIDDLE_TAB).require_close_button().bounds.center)
    context.wait_strip("click the X of tab 2", "an Undo item in the place of tab 2", SECOND_TAB_CLOSED, MIDDLE_TAB,
        TAB_WORDS[LAST_TAB])


# A right-click on the first tab opens its menu, which stays open after the release and leaves the last tab selected.
# The row MOVE_RIGHT in it moves the first tab after the second, as a click on the tab that is first then shows. The
# strip holds three tabs before the move too, and a look at it during the move can find a tab beside its X. So the case
# first waits for the menu to close, which it does together with the move.
def menu_of_a_tab_moves_it(context: CaseContext) -> None:
    context.prepare_tabs()
    context.actions.click(open_first_tab_menu(context).bounds.center)
    wait_menu_closed(context, f"click {MOVE_RIGHT!r}")
    context.wait_strip(f"click {MOVE_RIGHT!r}", "three tabs", THREE_TABS, LAST_TAB, TAB_WORDS[LAST_TAB])
    context.click_tab(FIRST_TAB)
    context.wait_selected("click tab 1 after the move", FIRST_TAB, TAB_WORDS[MIDDLE_TAB])


# Right-clicks the first tab, requires its menu open and returns the row MOVE_RIGHT of it.
def open_first_tab_menu(context: CaseContext) -> Control:
    context.actions.click(context.strip().tab(FIRST_TAB).bounds.center, MouseButton.RIGHT)
    row, *_ = context.settle("right-click tab 1", "the menu of the tab open", lambda: _menu_rows(context), bool)
    return row


# The rows MOVE_RIGHT of the open menu of a tab, or none while it is closed.
def _menu_rows(context: CaseContext) -> list[Control]:
    return context.locators().named(MOVE_RIGHT)


# Waits until the step has closed the menu of a tab.
def wait_menu_closed(context: CaseContext, step: str) -> None:
    context.wait(step, "the menu closed", lambda: _menu_rows(context), lambda rows: not rows)


# On a Mac, where a click with Control held is a right click, such a click on the X of the tab at the place, counting
# from 0, opens the menu of the tab, and the strip is as before once Escape closed it. Does nothing on the other
# systems.
def control_click_leaves_the_tab_open(context: CaseContext, index: int) -> None:
    if context.profile.operating_system != OperatingSystem.MACOS:
        return

    before = context.strip()
    step = f"click the X of tab {index + 1} with Control held"
    context.actions.control_click(before.tab(index).require_close_button().bounds.center)
    context.settle(step, "the menu of the tab open", lambda: _menu_rows(context), bool)
    context.actions.press_keys(Key.ESCAPE)
    wait_menu_closed(context, "press Escape")
    _hold_strip(context, step, before)


# A double-click on the X of a tab leaves an Undo item in its place and the last tab selected, although the second tab
# then lies under the pointer.
def double_click_on_a_close_button_closes_one_tab(context: CaseContext) -> None:
    context.prepare_tabs()
    context.actions.click(context.strip().tab(FIRST_TAB).require_close_button().bounds.center, count=2)
    context.wait_strip("double-click the X of tab 1", "an Undo item in the place of tab 1", FIRST_TAB_CLOSED,
        MIDDLE_TAB, TAB_WORDS[LAST_TAB])


# A middle click on a tab that is not selected leaves an Undo item in its place and keeps the selected tab. A click on
# that item brings back the same tab in its place, with its page as it was, and selects it.
def undo_item_brings_a_closed_tab_back(context: CaseContext) -> None:
    context.prepare_tabs()
    context.middle_click_tab(MIDDLE_TAB)
    context.wait_selected("middle-click tab 2", MIDDLE_TAB, TAB_WORDS[LAST_TAB])
    context.actions.click(context.strip().undo_items[0].bounds.center)
    context.wait_strip("click the Undo item", "tab 2 back in its place", THREE_TABS, MIDDLE_TAB,
        TAB_WORDS[MIDDLE_TAB])


# A drag of the first tab past the middle of the second moves it after the second, while the button is held, and it
# stays there after the release. A click on the tab that is first then selects it, with its page as it was.
def dragging_a_tab_reorders_the_tabs(context: CaseContext) -> None:
    context.prepare_tabs()
    context.click_tab(FIRST_TAB)
    drag_first_tab_after_second(context)
    context.actions.release()
    context.wait_selected("release the dragged tab", MIDDLE_TAB, TAB_WORDS[FIRST_TAB])
    context.click_tab(FIRST_TAB)
    context.wait_selected("click tab 1 after the drag", FIRST_TAB, TAB_WORDS[MIDDLE_TAB])


# After a release over another app's window, moves of the pointer across the strip move no tab: the drag ended with the
# release. Nothing is required while the button is still held.
def release_over_another_window_ends_the_drag(context: CaseContext) -> None:
    other_window = context.other_window("open another window over the strip")
    context.prepare_tabs()
    context.click_tab(FIRST_TAB)
    strip_area = context.locators().tab_list().bounds
    drag_first_tab_after_second(context)
    context.defer(other_window.close)
    other_window.open_over(strip_area)
    context.wait("open another window over the strip", "the app window not in the foreground", context.window,
        lambda window: not window.foreground)
    context.actions.release()
    sweep_over_tabs(context)
    other_window.close()
    sweep_over_tabs(context)


# Presses on the first tab and moves past the middle of the second, then requires the dragged tab second while the
# button is held, so that a press that started no drag fails the case.
def drag_first_tab_after_second(context: CaseContext) -> None:
    strip = context.strip()
    context.actions.press(strip.tab(FIRST_TAB).bounds.center)
    context.actions.move(_past_the_middle(strip.tab(MIDDLE_TAB)))
    context.wait("drag tab 1 past the middle of tab 2", "the dragged tab second", context.strip,
        lambda moved: moved.selected_index == MIDDLE_TAB)


# Moves the pointer past the middle of each tab in order with no button held, where a drag would move its tab after that
# tab, and requires the strip to stay as it was.
def sweep_over_tabs(context: CaseContext) -> None:
    before = context.wait("release the dragged tab", "it in its place", context.strip,
        lambda strip: strip.kinds == THREE_TABS)

    for tab in before.tabs:
        context.actions.move(_past_the_middle(tab))

    _hold_strip(context, "move the pointer across the strip after the release", before)


# The point past the middle of the tab, on its right half.
def _past_the_middle(tab: StripEntry) -> Point:
    return point_in(tab.bounds, PAST_THE_MIDDLE, 0.5)


# Requires the strip to keep its kinds and its selected tab.
def _hold_strip(context: CaseContext, step: str, before: StripView) -> None:
    context.hold(step, f"{before!r} unchanged", context.strip,
        lambda strip: (strip.kinds, strip.selected_index) == (before.kinds, before.selected_index))


# The cases of the tabs that are the same on every target.
TAB_CASES = (
    Case("The plus adds one selected tab", plus_adds_one_selected_tab),
    Case("The X of a tab closes it into an Undo item", close_button_closes_a_tab),
    Case("A double-click on the X of a tab closes it alone", double_click_on_a_close_button_closes_one_tab),
    Case("A middle click closes a tab into an Undo item, which brings it back", undo_item_brings_a_closed_tab_back),
    Case("Dragging a tab reorders the tabs", dragging_a_tab_reorders_the_tabs),
    Case("The menu of a tab moves it", menu_of_a_tab_moves_it),
    Case("A release over another window ends a tab drag", release_over_another_window_ends_the_drag),
)


# The cases of the tabs on the target. Linux alone pastes on a middle click. Firefox pastes only on a click into a text
# box, so that a click on a tab would prove nothing in it.
def tab_cases(profile: TargetProfile) -> tuple[Case, ...]:
    if profile.operating_system != OperatingSystem.LINUX or profile.browser == Browser.FIREFOX:
        return TAB_CASES

    return (*TAB_CASES,
        Case("A middle click on the selected tab pastes nothing", middle_click_on_the_selected_tab_pastes_nothing))
