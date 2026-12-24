from collections.abc import Callable

from cases.case import Case
from cases.case_context import TAB_WORDS, CaseContext
from cases.entry_kind import EntryKind
from cases.headless_tests import MAC_CONTROL_TESTS, headless_tests
from cases.inert_shortcut import InertShortcut
from cases.shortcut import Shortcut
from cases.shortcut_action import ShortcutAction
from cases.shortcut_check import Expectation, Press, ShortcutCheck
from cases.shortcuts import inert_shortcuts, shortcuts
from cases.tab_cases import SECOND_TAB_CLOSED, THREE_TABS
from cases.target_profile import TargetProfile

# The kinds of the strip of prepare_tabs after one tab more.
FOUR_TABS = (EntryKind.TAB, EntryKind.TAB, EntryKind.TAB, EntryKind.TAB, EntryKind.PLUS)

# The text a case types before a key that must leave the search box alone.
SEARCH_TEXT = "pal"

# The tabs of prepare_tabs that the keys start from and select, counting from 0.
FIRST_TAB = 0
MIDDLE_TAB = 1
LAST_TAB = len(TAB_WORDS) - 1


# Presses the shortcut and requires one tab more, after the others, selected, its search box empty.
def _new_tab(shortcut: Shortcut) -> ShortcutCheck:
    # Presses the shortcut and, when the app received it, checks the strip and the search box.
    def expect(context: CaseContext, press: Press) -> None:
        if not press():
            return

        context.settle(f"press {shortcut.text}", "a fourth tab, selected, its search box empty", context.snapshot,
            lambda snapshot: (snapshot.kinds, snapshot.selected_index, snapshot.search_value) == (FOUR_TABS, 3, ""))

    return ShortcutCheck("adds a selected tab", CaseContext.prepare_tabs, expect)


# With tab 2 selected, presses the shortcut and requires an Undo item in its place and tab 3 selected.
def _close_tab(shortcut: Shortcut) -> ShortcutCheck:
    # Presses the shortcut and, when the app received it, checks the strip and the selection.
    def expect(context: CaseContext, press: Press) -> None:
        if not press():
            return

        context.settle(f"press {shortcut.text}", "an Undo item in the place of tab 2", context.strip,
            lambda strip: strip.kinds == SECOND_TAB_CLOSED)
        context.wait_selected(f"press {shortcut.text}", 1, TAB_WORDS[2])

    return ShortcutCheck("closes the selected tab into an Undo item", _prepare_with_selected(1), expect)


# With tab 2 closed, presses the shortcut and requires the same tab back in its place, selected.
def _restore_tab(shortcut: Shortcut) -> ShortcutCheck:
    # Builds the tabs and closes tab 2.
    def prepare(context: CaseContext) -> None:
        context.prepare_tabs()
        context.middle_click_tab(1)

    # Presses the shortcut and, when the app received it, checks the strip and the selection.
    def expect(context: CaseContext, press: Press) -> None:
        if not press():
            return

        context.settle(f"press {shortcut.text}", "tab 2 back in its place", context.strip,
            lambda strip: strip.kinds == THREE_TABS)
        context.wait_selected(f"press {shortcut.text}", 1, TAB_WORDS[1])

    return ShortcutCheck("brings back the tab closed last", prepare, expect)


# With another tab selected, presses the shortcut and requires the tab of its number selected, or, past the last tab,
# nothing changed in the app and the key canceled in a browser, which shows nothing either when it acts on a number past
# its own last tab. The case starts on tab 1 so that a ninth digit that selected the last tab fails it.
def _select_tab(shortcut: Shortcut) -> ShortcutCheck:
    number = shortcut.tab_number

    if number is None:
        raise ValueError(f"{shortcut.text} selects no tab by its number.")

    start = LAST_TAB if number == 1 else FIRST_TAB

    if number > len(TAB_WORDS):
        return ShortcutCheck(f"does nothing with {len(TAB_WORDS)} tabs", _prepare_with_selected(start),
            _expect_canceled_and_unchanged)

    return ShortcutCheck(f"selects tab {number}", _prepare_with_selected(start),
        _expect_selected(shortcut, number - 1))


# With tab 2 selected, presses the shortcut and requires tab 3 selected.
def _next_tab(shortcut: Shortcut) -> ShortcutCheck:
    return ShortcutCheck("selects the next tab", _prepare_with_selected(MIDDLE_TAB),
        _expect_selected(shortcut, LAST_TAB))


# With the last tab selected, presses the shortcut and requires tab 1 selected.
def _next_tab_after_the_last(shortcut: Shortcut) -> ShortcutCheck:
    return ShortcutCheck("on the last tab selects the first", _prepare_with_selected(LAST_TAB),
        _expect_selected(shortcut, FIRST_TAB))


# With tab 2 selected, presses the shortcut and requires tab 1 selected.
def _previous_tab(shortcut: Shortcut) -> ShortcutCheck:
    return ShortcutCheck("selects the previous tab", _prepare_with_selected(MIDDLE_TAB),
        _expect_selected(shortcut, FIRST_TAB))


# With tab 1 selected, presses the shortcut and requires the last tab selected.
def _previous_tab_before_the_first(shortcut: Shortcut) -> ShortcutCheck:
    return ShortcutCheck("on the first tab selects the last", _prepare_with_selected(FIRST_TAB),
        _expect_selected(shortcut, LAST_TAB))


# With text in the search box, presses the shortcut and requires nothing changed: no page has a history yet, so back
# and forward have nowhere to go, and the key moves no caret and types nothing (platform decision 12).
def _history(shortcut: Shortcut) -> ShortcutCheck:
    # Types the text into the search box.
    def prepare(context: CaseContext) -> None:
        context.type_in_search(SEARCH_TEXT)

    return ShortcutCheck("does nothing while no page has a history", prepare, _expect_unchanged)


# The checks of each action that a shortcut case checks, each in a case of its own, since a browser that keeps a key may
# show another of its tabs, after which no second press reaches the page. The word moves have a case of their own in
# search_cases.
CHECKS: dict[ShortcutAction, tuple[Callable[[Shortcut], ShortcutCheck], ...]] = {
    ShortcutAction.NEW_TAB: (_new_tab,),
    ShortcutAction.CLOSE_TAB: (_close_tab,),
    ShortcutAction.RESTORE_TAB: (_restore_tab,),
    ShortcutAction.SELECT_TAB: (_select_tab,),
    ShortcutAction.NEXT_TAB: (_next_tab, _next_tab_after_the_last),
    ShortcutAction.PREVIOUS_TAB: (_previous_tab, _previous_tab_before_the_first),
    ShortcutAction.BACK: (_history,),
    ShortcutAction.FORWARD: (_history,),
}


# A preparation that builds the tabs of prepare_tabs and selects the tab at the place, counting from 0.
def _prepare_with_selected(index: int) -> Callable[[CaseContext], None]:
    # Builds the tabs and selects the one at the place.
    def prepare(context: CaseContext) -> None:
        context.prepare_tabs()
        context.click_tab(index)

    return prepare


# Presses the shortcut and, when the app received it, requires the tab at the place, counting from 0, selected.
def _expect_selected(shortcut: Shortcut, index: int) -> Expectation:
    # Presses the shortcut and, when the app received it, checks the selection.
    def expect(context: CaseContext, press: Press) -> None:
        if press():
            context.wait_selected(f"press {shortcut.text}", index, TAB_WORDS[index])

    return expect


# Presses with the search box focused and, when the app received the key, requires the strip, the search box and its
# caret to stay as they were. A key the browser kept was held unchanged by the press itself.
def _expect_unchanged(context: CaseContext, press: Press) -> None:
    context.focus_search()
    before = context.snapshot()

    if press():
        context.hold_unchanged("press the key", before)


# The same, and requires that the page canceled a key it received in a browser.
def _expect_canceled_and_unchanged(context: CaseContext, press: Press) -> None:
    _expect_unchanged(context, press)
    context.require_canceled()


# Presses the shortcut in the focused search box, in a browser as its key observer measures it, with the headless
# tests that cover its action on the system for a key the browser keeps, and returns whether the app received it.
def _press(context: CaseContext, shortcut: Shortcut) -> bool:
    return context.press_shortcut(shortcut.chord, headless_tests(context.profile.operating_system, shortcut.action))


# The case of the check of the shortcut: prepare, press it in the focused search box, require its effect. Every target
# presses every shortcut, also in a browser, which measures where each press went (see CaseContext.press_shortcut).
def _shortcut_case(shortcut: Shortcut, check: ShortcutCheck) -> Case:
    # Prepares the app and checks the shortcut.
    def run(context: CaseContext) -> None:
        check.prepare(context)
        check.expect(context, lambda: _press(context, shortcut))

    return Case(f"{shortcut.text} {check.description}", run)


# The case of the inert chord and the check of its counterpart: prepared as for the counterpart, the chord changes
# nothing and types nothing, and then the counterpart has its effect, so that a target where no key reaches the app
# fails the case. The counterpart is pressed and judged also when the browser kept the inert chord.
def _inert_case(inert: InertShortcut, check: ShortcutCheck) -> Case:
    # Presses the inert chord first, and its counterpart after it.
    def run(context: CaseContext) -> None:
        check.prepare(context)
        _expect_unchanged(context, lambda: context.press_shortcut(inert.chord, MAC_CONTROL_TESTS))
        check.expect(context, lambda: _press(context, inert.counterpart))

    return Case(f"{inert.text} does nothing, then {inert.counterpart.text} {check.description}", run)


# The case of the two shortcuts pressed in turn in one app: from tab 2 twice the next tab, past the last to the first,
# then twice the previous one, past the first to the last.
def cycling_case(next_tab: Shortcut, previous_tab: Shortcut) -> Case:
    # Selects tab 2, and checks the selection after each press.
    def run(context: CaseContext) -> None:
        _prepare_with_selected(MIDDLE_TAB)(context)

        for shortcut, index in ((next_tab, LAST_TAB), (next_tab, FIRST_TAB), (previous_tab, LAST_TAB),
            (previous_tab, MIDDLE_TAB)):
            _expect_selected(shortcut, index)(context, lambda: _press(context, shortcut))

    return Case(f"{next_tab.text} twice, then {previous_tab.text} twice go from tab to tab", run)


# The checks of the shortcut.
def _checks(shortcut: Shortcut) -> tuple[ShortcutCheck, ...]:
    return tuple(check(shortcut) for check in CHECKS[shortcut.action])


# The shortcuts of the target's system that a case checks.
def checked_shortcuts(profile: TargetProfile) -> tuple[Shortcut, ...]:
    return tuple(shortcut for shortcut in shortcuts(profile.operating_system) if shortcut.action in CHECKS)


# The shortcut cases of the target: one per check of each checked shortcut, and one per check of an inert chord's
# counterpart that changes the strip, so that the counterpart shows that keys reach the app. The desktop app also gets a
# case for each pair of next and previous tab keys pressed in turn, which a browser that keeps them would leave.
def shortcut_cases(profile: TargetProfile) -> tuple[Case, ...]:
    checked = checked_shortcuts(profile)
    single = tuple(_shortcut_case(shortcut, check) for shortcut in checked for check in _checks(shortcut))
    inert = tuple(_inert_case(chord, check) for chord in inert_shortcuts(profile.operating_system)
        if chord.counterpart.tab_number is None or chord.counterpart.tab_number <= len(TAB_WORDS)
        for check in _checks(chord.counterpart))
    pairs = zip(_of_action(checked, ShortcutAction.NEXT_TAB), _of_action(checked, ShortcutAction.PREVIOUS_TAB),
        strict=True) if profile.is_desktop else ()
    return single + inert + tuple(cycling_case(*pair) for pair in pairs)


# The shortcuts of the action among the shortcuts, in their order.
def _of_action(among: tuple[Shortcut, ...], action: ShortcutAction) -> list[Shortcut]:
    return [shortcut for shortcut in among if shortcut.action == action]
