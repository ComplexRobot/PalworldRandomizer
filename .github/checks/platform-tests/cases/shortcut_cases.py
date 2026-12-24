from collections.abc import Callable

from cases.case import Case
from cases.case_context import TAB_WORDS, CaseContext
from cases.entry_kind import EntryKind
from cases.headless_tests import MAC_CONTROL_TESTS, headless_tests
from cases.inert_shortcut import InertShortcut
from cases.kept_chords import kept_chords
from cases.left_chords import left_chords
from cases.shortcut import Shortcut, chord_text
from cases.shortcut_action import ShortcutAction
from cases.shortcut_check import Expectation, Press, ShortcutCheck
from cases.shortcuts import inert_shortcuts, shortcut_for, shortcuts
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


# With another tab selected, presses the shortcut and requires the tab of its number selected.
def _select_tab(shortcut: Shortcut) -> ShortcutCheck:
    number = shortcut.tab_number

    if number is None:
        raise ValueError(f"{shortcut.text} selects no tab by its number.")

    return ShortcutCheck(f"selects tab {number}", _prepare_with_selected(LAST_TAB if number == 1 else FIRST_TAB),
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
# show another of its tabs, after which no second press reaches the page. The digits past the last tab and the word
# moves, in search_cases, have cases of their own.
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


# The case of a shortcut that the app leaves to the browser: with tab 2 selected, which has a tab on each side, a press
# of it leaves tab 2 selected.
def _left_case(shortcut: Shortcut) -> Case:
    # Selects tab 2, presses the shortcut and checks the selection.
    def run(context: CaseContext) -> None:
        _prepare_with_selected(MIDDLE_TAB)(context)
        context.press_left_shortcut(shortcut.chord)
        context.wait_selected(f"press {shortcut.text}", MIDDLE_TAB, TAB_WORDS[MIDDLE_TAB])

    return Case(f"{shortcut.text} leaves the app's tab alone", run)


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


# The case of the shortcuts with a digit past the last tab, pressed one after the other on tab 1: each changes nothing
# in the app, so that a ninth digit that selected the last tab fails it, and the page cancels each in a browser, which
# shows nothing either when it acts on a number past its own last tab.
def _past_the_last_tab_case(beyond: list[Shortcut]) -> Case:
    # Presses each shortcut on tab 1 and requires that it changes nothing.
    def run(context: CaseContext) -> None:
        _prepare_with_selected(FIRST_TAB)(context)

        for shortcut in beyond:
            context.focus_search()
            before = context.snapshot()

            if _press(context, shortcut):
                context.hold_unchanged(f"press {shortcut.text}", before)
                context.require_canceled()

    return Case(f"{beyond[0].text} to {beyond[-1].text} do nothing with {len(TAB_WORDS)} tabs", run)


# With tab 2 selected, presses the two shortcuts in turn in one app: twice the next tab, past the last to the first,
# then twice the previous one, past the first to the last and back to tab 2.
def _cycle(context: CaseContext, next_tab: Shortcut, previous_tab: Shortcut) -> None:
    for shortcut, index in ((next_tab, LAST_TAB), (next_tab, FIRST_TAB), (previous_tab, LAST_TAB),
        (previous_tab, MIDDLE_TAB)):
        _expect_selected(shortcut, index)(context, lambda: _press(context, shortcut))


# The case of the two shortcuts pressed in turn in one app.
def cycling_case(next_tab: Shortcut, previous_tab: Shortcut) -> Case:
    # Selects tab 2, and checks the selection after each press.
    def run(context: CaseContext) -> None:
        _prepare_with_selected(MIDDLE_TAB)(context)
        _cycle(context, next_tab, previous_tab)

    return Case(f"{next_tab.text} twice, then {previous_tab.text} twice go from tab to tab", run)


# A middle click on tab 2 closes it, the shortcut for that brings it back, and each pair of keys for the next and the
# previous tab then goes from tab to tab, all in one app.
def tab_keys_work_in_turn(context: CaseContext) -> None:
    restore_tab = shortcut_for(context.profile.operating_system, ShortcutAction.RESTORE_TAB)
    check = _restore_tab(restore_tab)
    check.prepare(context)
    check.expect(context, lambda: _press(context, restore_tab))

    for next_tab, previous_tab in _cycling_pairs(context.profile):
        _cycle(context, next_tab, previous_tab)


# The checks of the shortcut on the target. A key that the browser keeps gets the first one alone, because each further
# one would only show once more that the browser kept it.
def _checks(shortcut: Shortcut, profile: TargetProfile) -> tuple[ShortcutCheck, ...]:
    checks = CHECKS[shortcut.action]
    is_kept = chord_text(shortcut.chord) in kept_chords(profile)
    return tuple(check(shortcut) for check in (checks[:1] if is_kept else checks))


# The shortcuts of the target's system whose action a case checks: all that the app does not leave to the browser.
def checked_shortcuts(profile: TargetProfile) -> tuple[Shortcut, ...]:
    return tuple(shortcut for shortcut in shortcuts(profile.operating_system)
        if shortcut.action in CHECKS and shortcut.text not in left_chords(profile))


# The shortcut cases of the target: one per check of an inert chord's counterpart that changes the strip, so that the
# counterpart shows that keys reach the app, one per check of each other checked shortcut, one per shortcut that the app
# leaves to the browser, and one for the digits past the last tab. The desktop app also gets a case for each pair of
# next and previous tab keys pressed in turn, which a browser that keeps them would leave.
def shortcut_cases(profile: TargetProfile) -> tuple[Case, ...]:
    checked = checked_shortcuts(profile)
    chords = inert_shortcuts(profile.operating_system)
    counterparts = [chord.counterpart for chord in chords]
    single = tuple(_shortcut_case(shortcut, check) for shortcut in checked
        if shortcut not in counterparts and not _is_past_the_last_tab(shortcut) for check in _checks(shortcut, profile))
    left = tuple(_left_case(shortcut) for shortcut in shortcuts(profile.operating_system)
        if shortcut.text in left_chords(profile))
    beyond = _past_the_last_tab_case([shortcut for shortcut in checked if _is_past_the_last_tab(shortcut)])
    inert = tuple(_inert_case(chord, check) for chord in chords
        if not _is_past_the_last_tab(chord.counterpart) for check in _checks(chord.counterpart, profile))
    pairs = _cycling_pairs(profile) if profile.is_desktop else ()
    return (*single, *left, beyond, *inert, *(cycling_case(*pair) for pair in pairs))


# Whether the shortcut selects a tab by a number past the last tab of prepare_tabs.
def _is_past_the_last_tab(shortcut: Shortcut) -> bool:
    return shortcut.tab_number is not None and shortcut.tab_number > len(TAB_WORDS)


# Each shortcut for the next tab on the target with that for the previous one beside it.
def _cycling_pairs(profile: TargetProfile) -> list[tuple[Shortcut, Shortcut]]:
    checked = checked_shortcuts(profile)
    return list(zip(_of_action(checked, ShortcutAction.NEXT_TAB), _of_action(checked, ShortcutAction.PREVIOUS_TAB),
        strict=True))


# The shortcuts of the action among the shortcuts, in their order.
def _of_action(among: tuple[Shortcut, ...], action: ShortcutAction) -> list[Shortcut]:
    return [shortcut for shortcut in among if shortcut.action == action]
