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

# The times a case presses the key that selects the next or the previous tab.
PRESSES_IN_TURN = 2

# The tab, counting from 0, that is selected before the next or the previous tab key.
MIDDLE_TAB = 1


# Presses the shortcut and requires one tab more, after the others, selected, its search box empty.
def _new_tab(shortcut: Shortcut) -> ShortcutCheck:
    def expect(context: CaseContext, press: Press) -> None:
        if not press():
            return

        context.settle(f"press {shortcut.text}", "a fourth tab, selected, its search box empty", context.snapshot,
            lambda snapshot: (snapshot.kinds, snapshot.selected_index, snapshot.search_value) == (FOUR_TABS, 3, ""))

    return ShortcutCheck("adds a selected tab", CaseContext.prepare_tabs, expect)


# With tab 2 selected, presses the shortcut and requires an Undo item in its place and tab 3 selected.
def _close_tab(shortcut: Shortcut) -> ShortcutCheck:
    def expect(context: CaseContext, press: Press) -> None:
        if not press():
            return

        context.settle(f"press {shortcut.text}", "an Undo item in the place of tab 2", context.strip,
            lambda strip: strip.kinds == SECOND_TAB_CLOSED)
        context.wait_selected(f"press {shortcut.text}", 1, TAB_WORDS[2])

    return ShortcutCheck("closes the selected tab into an Undo item", _prepare_with_selected(1), expect)


# With tab 2 closed, presses the shortcut and requires the same tab back in its place, selected.
def _restore_tab(shortcut: Shortcut) -> ShortcutCheck:
    def prepare(context: CaseContext) -> None:
        context.prepare_tabs()
        context.middle_click_tab(1)

    def expect(context: CaseContext, press: Press) -> None:
        if not press():
            return

        context.settle(f"press {shortcut.text}", "tab 2 back in its place", context.strip,
            lambda strip: strip.kinds == THREE_TABS)
        context.wait_selected(f"press {shortcut.text}", 1, TAB_WORDS[1])

    return ShortcutCheck("brings back the tab closed last", prepare, expect)


# With another tab selected, presses the shortcut and requires the tab of its number selected, or, past the last tab,
# nothing changed. The case starts on tab 1 so that a ninth digit that selected the last tab fails it.
def _select_tab(shortcut: Shortcut) -> ShortcutCheck:
    number = shortcut.tab_number

    if number is None:
        raise ValueError(f"{shortcut.text} selects no tab by its number.")

    start = len(TAB_WORDS) - 1 if number == 1 else 0

    if number > len(TAB_WORDS):
        return ShortcutCheck(f"does nothing with {len(TAB_WORDS)} tabs", _prepare_with_selected(start),
            _expect_unchanged)

    def expect(context: CaseContext, press: Press) -> None:
        if not press():
            return

        context.wait_selected(f"press {shortcut.text}", number - 1, TAB_WORDS[number - 1])

    return ShortcutCheck(f"selects tab {number}", _prepare_with_selected(start), expect)


# With tab 2 selected, presses the shortcut twice and requires tab 3, then tab 1, selected.
def _next_tab(shortcut: Shortcut) -> ShortcutCheck:
    return ShortcutCheck("selects the next tab, after the last the first", _prepare_with_selected(MIDDLE_TAB),
        _expect_selected_in_turn(shortcut, 1))


# With tab 2 selected, presses the shortcut twice and requires tab 1, then tab 3, selected.
def _previous_tab(shortcut: Shortcut) -> ShortcutCheck:
    return ShortcutCheck("selects the previous tab, before the first the last", _prepare_with_selected(MIDDLE_TAB),
        _expect_selected_in_turn(shortcut, -1))


# With text in the search box, presses the shortcut and requires nothing changed: no page has a history yet, so back
# and forward have nowhere to go, and the key moves no caret and types nothing (platform decision 12).
def _history(shortcut: Shortcut) -> ShortcutCheck:
    def prepare(context: CaseContext) -> None:
        context.type_in_search(SEARCH_TEXT)

    return ShortcutCheck("does nothing while no page has a history", prepare, _expect_unchanged)


# The check of each action that a shortcut case checks. The word moves have a case of their own in search_cases.
CHECKS: dict[ShortcutAction, Callable[[Shortcut], ShortcutCheck]] = {
    ShortcutAction.NEW_TAB: _new_tab,
    ShortcutAction.CLOSE_TAB: _close_tab,
    ShortcutAction.RESTORE_TAB: _restore_tab,
    ShortcutAction.SELECT_TAB: _select_tab,
    ShortcutAction.NEXT_TAB: _next_tab,
    ShortcutAction.PREVIOUS_TAB: _previous_tab,
    ShortcutAction.BACK: _history,
    ShortcutAction.FORWARD: _history,
}


# A preparation that builds the tabs of prepare_tabs and selects the tab at the place, counting from 0.
def _prepare_with_selected(index: int) -> Callable[[CaseContext], None]:
    def prepare(context: CaseContext) -> None:
        context.prepare_tabs()
        context.click_tab(index)

    return prepare


# Starting on MIDDLE_TAB, presses the shortcut PRESSES_IN_TURN times, and after each press the app received requires
# the tab one step on selected, after the last the first and before the first the last. A press the browser kept
# leaves the selection where it was, and the next press is still made and judged.
def _expect_selected_in_turn(shortcut: Shortcut, step: int) -> Expectation:
    def expect(context: CaseContext, press: Press) -> None:
        place = MIDDLE_TAB

        for _ in range(PRESSES_IN_TURN):
            if press():
                place = (place + step) % len(TAB_WORDS)
                context.wait_selected(f"press {shortcut.text}", place, TAB_WORDS[place])

    return expect


# Presses with the search box focused and, when the app received the key, requires the strip, the search box and its
# caret to stay as they were. A key the browser kept was held unchanged by the press itself.
def _expect_unchanged(context: CaseContext, press: Press) -> None:
    context.focus_search()
    before = context.snapshot()

    if press():
        context.hold_unchanged("press the key", before)


# Presses the shortcut in the focused search box, in a browser as its key observer measures it, with the headless
# tests that cover its action on the system for a key the browser keeps, and returns whether the app received it.
def _press(context: CaseContext, shortcut: Shortcut) -> bool:
    return context.press_shortcut(shortcut.chord, headless_tests(context.profile.operating_system, shortcut.action))


# The case of the shortcut: prepare, press it in the focused search box, require its effect. Every target presses
# every shortcut, also in a browser, which measures where each press went (see CaseContext.press_shortcut).
def _shortcut_case(shortcut: Shortcut) -> Case:
    check = CHECKS[shortcut.action](shortcut)

    def run(context: CaseContext) -> None:
        check.prepare(context)
        check.expect(context, lambda: _press(context, shortcut))

    return Case(f"{shortcut.text} {check.description}", run)


# The case of the inert chord: prepared as for its counterpart, the chord changes nothing and types nothing, and then
# the counterpart has its effect, so that a target where no key reaches the app fails the case. The counterpart is
# pressed and judged also when the browser kept the inert chord.
def _inert_case(inert: InertShortcut) -> Case:
    check = CHECKS[inert.counterpart.action](inert.counterpart)

    def run(context: CaseContext) -> None:
        check.prepare(context)
        _expect_unchanged(context, lambda: context.press_shortcut(inert.chord, MAC_CONTROL_TESTS))
        check.expect(context, lambda: _press(context, inert.counterpart))

    return Case(f"{inert.text} does nothing, then {inert.counterpart.text} {check.description}", run)


# The shortcuts of the target's system that a case checks.
def checked_shortcuts(profile: TargetProfile) -> tuple[Shortcut, ...]:
    return tuple(shortcut for shortcut in shortcuts(profile.operating_system) if shortcut.action in CHECKS)


# The shortcut cases of the target: one per checked shortcut, and one per inert chord whose counterpart changes the
# strip, so that the counterpart shows that keys reach the app.
def shortcut_cases(profile: TargetProfile) -> tuple[Case, ...]:
    inert = tuple(_inert_case(chord) for chord in inert_shortcuts(profile.operating_system)
        if chord.counterpart.tab_number is None or chord.counterpart.tab_number <= len(TAB_WORDS))
    return tuple(map(_shortcut_case, checked_shortcuts(profile))) + inert
