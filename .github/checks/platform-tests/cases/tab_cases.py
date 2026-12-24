from cases.case import Case
from cases.case_context import TAB_WORDS, CaseContext
from cases.entry_kind import EntryKind
from cases.geometry import point_in
from cases.operating_system import OperatingSystem
from cases.strip_entry import StripEntry
from cases.strip_view import StripView
from driver.key import Key
from driver.point import Point

# Where in another tab a drag moves the pointer, as a fraction of that tab's width: past its middle, so that the dragged
# tab goes after it.
PAST_THE_MIDDLE = 0.75

# The kinds of the strip of prepare_tabs after its first tab closed, and after its second one did.
FIRST_TAB_CLOSED = (EntryKind.UNDO_ITEM, EntryKind.TAB, EntryKind.TAB, EntryKind.PLUS)
SECOND_TAB_CLOSED = (EntryKind.TAB, EntryKind.UNDO_ITEM, EntryKind.TAB, EntryKind.PLUS)

# The kinds of the strip of prepare_tabs.
THREE_TABS = (EntryKind.TAB, EntryKind.TAB, EntryKind.TAB, EntryKind.PLUS)


# The plus adds one tab, after the others, selects it, and its page's search box is empty. No second tab follows.
def plus_adds_one_selected_tab(context: CaseContext) -> None:
    context.type_in_search("pal")
    count = len(context.strip().tabs)
    context.add_tab()
    context.hold("click the plus", f"{count + 1} tabs, the last selected", context.strip,
        lambda strip: (len(strip.tabs), strip.selected_index) == (count + 1, count))


# A click on a tab selects it, and its page shows again with its search box as it was.
def clicking_a_tab_selects_it(context: CaseContext) -> None:
    context.prepare_tabs()
    context.click_tab(0)
    context.wait_selected("click tab 1", 0, TAB_WORDS[0])


# A middle click on a tab that is not selected leaves an Undo item in its place and keeps the selected tab.
def middle_click_closes_a_tab(context: CaseContext) -> None:
    context.prepare_tabs()
    context.middle_click_tab(1)
    context.wait_selected("middle-click tab 2", 1, TAB_WORDS[2])


# A middle click on the selected tab closes it and pastes nothing into the search box of the page that shows then,
# although Linux pastes the text marked last on a middle click. The text is marked in the page of the closed tab.
def middle_click_on_the_selected_tab_pastes_nothing(context: CaseContext) -> None:
    context.add_tab()
    context.type_in_search("pal")
    context.actions.press_keys(Key.CONTROL, "a")
    context.middle_click_tab(1)
    context.wait_selected("middle-click tab 2", 0, "")


# A click on the X of the selected tab leaves an Undo item in its place and selects the tab to its right. On a Mac, a
# click with Control held leaves the tab open before that.
def close_button_closes_a_tab(context: CaseContext) -> None:
    context.prepare_tabs()
    context.click_tab(1)
    control_click_leaves_the_tab_open(context, 1)
    close_button = context.locators().close_button(context.strip().tab(1))
    context.actions.click(close_button.bounds.center)
    context.settle("click the X of tab 2", "an Undo item in the place of tab 2", context.strip,
        lambda strip: strip.kinds == SECOND_TAB_CLOSED)
    context.wait_selected("click the X of tab 2", 1, TAB_WORDS[2])


# On a Mac, where a click with Control held is a right click, such a click on the X of the tab at the place, counting
# from 0, leaves the strip as it is. Does nothing on the other systems.
def control_click_leaves_the_tab_open(context: CaseContext, index: int) -> None:
    if context.profile.operating_system != OperatingSystem.MACOS:
        return

    before = context.strip()
    context.control_click(context.locators().close_button(before.tab(index)).bounds.center)
    context.hold(f"click the X of tab {index + 1} with Control held", f"{before!r} unchanged", context.strip,
        lambda strip: _same_order(strip, before))


# A double-click on the X of a tab leaves an Undo item in its place and the last tab selected, although the second tab
# then lies under the pointer.
def double_click_on_a_close_button_closes_one_tab(context: CaseContext) -> None:
    context.prepare_tabs()
    context.actions.click(context.locators().close_button(context.strip().tab(0)).bounds.center, count=2)
    context.settle("double-click the X of tab 1", "an Undo item in the place of tab 1", context.strip,
        lambda strip: strip.kinds == FIRST_TAB_CLOSED)
    context.wait_selected("double-click the X of tab 1", 1, TAB_WORDS[2])


# A click on an Undo item brings back the same tab in its place, with its page as it was, and selects it.
def undo_brings_the_tab_back(context: CaseContext) -> None:
    context.prepare_tabs()
    context.middle_click_tab(1)
    context.actions.click(context.strip().undo_items[0].bounds.center)
    context.settle("click the Undo item", "tab 2 back in its place", context.strip,
        lambda strip: strip.kinds == THREE_TABS)
    context.wait_selected("click the Undo item", 1, TAB_WORDS[1])


# A drag of the first tab past the middle of the second moves it after the second, while the button is held, and it
# stays there after the release.
def dragging_a_tab_reorders_the_tabs(context: CaseContext) -> None:
    context.prepare_tabs()
    context.click_tab(0)
    drag_first_tab_after_second(context)
    context.actions.release()
    context.wait_selected("release the dragged tab", 1, TAB_WORDS[0])
    context.click_tab(0)
    context.wait_selected("click tab 1 after the drag", 0, TAB_WORDS[1])


# After a release over another app's window, moves of the pointer across the strip move no tab: the drag ended with the
# release (platform decisions 10 and 18). Nothing is required while the button is still held.
def release_over_another_window_ends_the_drag(context: CaseContext) -> None:
    other_window = context.other_window("open another window over the strip")
    context.prepare_tabs()
    context.click_tab(0)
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
    context.actions.press(strip.tab(0).bounds.center)
    context.actions.move(_past_the_middle(strip.tab(1)))
    context.wait("drag tab 1 past the middle of tab 2", "the dragged tab second", context.strip,
        lambda moved: moved.selected_index == 1)


# Moves the pointer past the middle of each tab in order with no button held, where a drag would move its tab after that
# tab, and requires the strip to stay as it was.
def sweep_over_tabs(context: CaseContext) -> None:
    before = context.strip()

    for tab in before.tabs:
        context.actions.move(_past_the_middle(tab))

    context.hold("move the pointer across the strip after the release", f"{before!r} unchanged", context.strip,
        lambda strip: _same_order(strip, before))


# The point past the middle of the tab, on its right half.
def _past_the_middle(tab: StripEntry) -> Point:
    return point_in(tab.bounds, PAST_THE_MIDDLE, 0.5)


# Whether the two reads of the strip hold the same kinds with the same tab selected.
def _same_order(first: StripView, second: StripView) -> bool:
    return (first.kinds, first.selected_index) == (second.kinds, second.selected_index)


# The cases of the tabs that are the same on every target.
TAB_CASES = (
    Case("The plus adds one selected tab", plus_adds_one_selected_tab),
    Case("A click on a tab selects it", clicking_a_tab_selects_it),
    Case("A middle click closes a tab into an Undo item", middle_click_closes_a_tab),
    Case("The X of a tab closes it into an Undo item", close_button_closes_a_tab),
    Case("A double-click on the X of a tab closes it alone", double_click_on_a_close_button_closes_one_tab),
    Case("A click on an Undo item brings its tab back", undo_brings_the_tab_back),
    Case("Dragging a tab reorders the tabs", dragging_a_tab_reorders_the_tabs),
    Case("A release over another window ends a tab drag", release_over_another_window_ends_the_drag),
)

# The cases of the tabs on Linux alone, which pastes on a middle click.
LINUX_TAB_CASES = (
    Case("A middle click on the selected tab pastes nothing", middle_click_on_the_selected_tab_pastes_nothing),
)
