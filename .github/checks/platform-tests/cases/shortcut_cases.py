from collections.abc import Callable

from cases.case import Case
from cases.case_context import TAB_WORDS, CaseContext
from cases.entry_kind import EntryKind
from cases.headless_tests import MAC_CONTROL_TESTS, headless_tests
from cases.inert_shortcut import InertShortcut
from cases.key_press_record import KeyPressRecord
from cases.operating_system import OperatingSystem
from cases.search_cases import TYPED
from cases.shortcut import Chord, Shortcut, chord_text
from cases.shortcut_action import ShortcutAction
from cases.shortcut_check import ShortcutCheck
from cases.shortcuts import inert_shortcuts, shortcut_for, shortcuts
from cases.tab_cases import SECOND_TAB_CLOSED, THREE_TABS

# The kinds of the strip of prepare_tabs after one tab more.
FOUR_TABS = (EntryKind.TAB, EntryKind.TAB, EntryKind.TAB, EntryKind.TAB, EntryKind.PLUS)

# The tabs of prepare_tabs that the keys start from and select, counting from 0, and the one that a key adds.
FIRST_TAB = 0
MIDDLE_TAB = 1
LAST_TAB = len(TAB_WORDS) - 1
ADDED_TAB = len(TAB_WORDS)


# With the tabs of prepare_tabs, the shortcut adds one tab after the others, selected, its search box empty.
def _new_tab(shortcut: Shortcut) -> ShortcutCheck:
    # Checks the strip and the search box.
    def require_effect(context: CaseContext) -> None:
        context.settle(f"press {shortcut.text}", "a fourth tab, selected, its search box empty", context.snapshot,
            lambda snapshot: (snapshot.kinds, snapshot.selected_index, snapshot.search_value)
                == (FOUR_TABS, ADDED_TAB, ""))

    return ShortcutCheck("adds a selected tab", CaseContext.prepare_tabs, require_effect)


# With tab 2 selected, the shortcut leaves an Undo item in its place and tab 3 selected.
def _close_tab(shortcut: Shortcut) -> ShortcutCheck:
    # Checks the strip and the selection.
    def require_effect(context: CaseContext) -> None:
        context.wait_strip(f"press {shortcut.text}", "an Undo item in the place of tab 2", SECOND_TAB_CLOSED,
            MIDDLE_TAB, TAB_WORDS[LAST_TAB])

    return ShortcutCheck("closes the selected tab into an Undo item", _prepare_with_middle_tab, require_effect)


# With tab 2 closed, the shortcut brings the same tab back in its place, selected.
def _restore_tab(shortcut: Shortcut) -> ShortcutCheck:
    # Builds the tabs and closes tab 2.
    def prepare(context: CaseContext) -> None:
        context.prepare_tabs()
        context.middle_click_tab(MIDDLE_TAB)

    # Checks the strip and the selection.
    def require_effect(context: CaseContext) -> None:
        context.wait_strip(f"press {shortcut.text}", "tab 2 back in its place", THREE_TABS, MIDDLE_TAB,
            TAB_WORDS[MIDDLE_TAB])

    return ShortcutCheck("brings back the tab closed last", prepare, require_effect)


# With tab 2 selected, the shortcut selects tab 3.
def _next_tab(shortcut: Shortcut) -> ShortcutCheck:
    return ShortcutCheck("selects the next tab", _prepare_with_middle_tab, _selected(shortcut, LAST_TAB))


# With tab 2 selected, the shortcut selects tab 1.
def _previous_tab(shortcut: Shortcut) -> ShortcutCheck:
    return ShortcutCheck("selects the previous tab", _prepare_with_middle_tab, _selected(shortcut, FIRST_TAB))


# The check of each action whose shortcuts have a case each, since a browser that keeps such a key may show another of
# its tabs, after which no second press reaches the page. The digits, back and forward and the word moves, in
# search_cases, share a case each.
CHECKS: dict[ShortcutAction, Callable[[Shortcut], ShortcutCheck]] = {
    ShortcutAction.NEW_TAB: _new_tab,
    ShortcutAction.CLOSE_TAB: _close_tab,
    ShortcutAction.RESTORE_TAB: _restore_tab,
    ShortcutAction.NEXT_TAB: _next_tab,
    ShortcutAction.PREVIOUS_TAB: _previous_tab,
}


# Builds the tabs of prepare_tabs and selects tab 2.
def _prepare_with_middle_tab(context: CaseContext) -> None:
    context.prepare_tabs()
    context.click_tab(MIDDLE_TAB)


# Requires the tab at the place, counting from 0, selected after a press of the shortcut.
def _selected(shortcut: Shortcut, index: int) -> Callable[[CaseContext], None]:
    return lambda context: context.wait_selected(f"press {shortcut.text}", index, TAB_WORDS[index])


# Presses the shortcut and requires its effect, unless the browser kept it. A key that a browser keeps stands in
# KEPT_CHORDS, and headless tests cover the app's reaction to it.
def _press(context: CaseContext, shortcut: Shortcut, require_effect: Callable[[CaseContext], None]) -> None:
    if not context.press_shortcut(shortcut).kept:
        require_effect(context)


# Presses the chord, which the covering tests cover, with the search box focused, and requires the strip, the search box
# and its caret to stay as they were. The press itself checks that for a key that the browser kept.
def _press_without_effect(context: CaseContext, chord: Chord, covering_tests: tuple[str, ...]) -> KeyPressRecord:
    context.focus_search()
    before = context.snapshot()
    record = context.press_chord(chord, covering_tests)

    if not record.kept:
        context.hold_unchanged(f"press {chord_text(chord)}", before)

    return record


# Presses the Control key, which must do nothing on a Mac.
def _press_inert(context: CaseContext, inert: InertShortcut) -> None:
    _press_without_effect(context, inert.chord, MAC_CONTROL_TESTS)


# The case of the shortcut: prepare as its check says, press it in the focused search box, require its effect. On a Mac,
# the inert chord beside it is pressed first and changes nothing, and the shortcut then shows that keys reach the app.
# It is pressed and judged also when the browser kept the inert chord.
def _shortcut_case(shortcut: Shortcut, inert: InertShortcut | None) -> Case:
    check = CHECKS[shortcut.action](shortcut)

    # Prepares the app and checks the inert chord and the shortcut.
    def run(context: CaseContext) -> None:
        check.prepare(context)

        if inert is not None:
            _press_inert(context, inert)

        _press(context, shortcut, check.require_effect)

    first = "" if inert is None else f"{inert.text} does nothing, then "
    return Case(f"{first}{shortcut.text} {check.description}", run)


# The case of the shortcuts with the digit of a tab, each pressed with another tab selected. The digit 1 comes last,
# because Safari keeps it and goes to its own first tab, after which no key reaches the page. The inert chord beside a
# shortcut is pressed before it, as in _shortcut_case.
def _digits_case(digits: list[Shortcut], inert_by_shortcut: dict[Shortcut, InertShortcut]) -> Case:
    # Presses each shortcut and checks the selection.
    def run(context: CaseContext) -> None:
        context.prepare_tabs()

        for shortcut in (*digits[1:], digits[0]):
            index = shortcut.tab_number - 1
            context.click_tab(LAST_TAB if index == FIRST_TAB else FIRST_TAB)

            if shortcut in inert_by_shortcut:
                _press_inert(context, inert_by_shortcut[shortcut])

            _press(context, shortcut, _selected(shortcut, index))

    inert = [inert_by_shortcut[shortcut] for shortcut in digits if shortcut in inert_by_shortcut]
    first = f"{inert[0].text} to {inert[-1].text} do nothing, then " if inert else ""
    return Case(f"{first}{digits[0].text} to {digits[-1].text} select their tabs", run)


# The case of the shortcuts with a digit past the last tab, pressed one after the other on tab 1: each changes nothing
# in the app, so that a ninth digit that selected the last tab fails it, and the page cancels each in a browser, which
# shows nothing either when it acts on a number past its own last tab.
def _past_the_last_tab_case(beyond: list[Shortcut]) -> Case:
    # Presses each shortcut on tab 1 and requires that it changes nothing.
    def run(context: CaseContext) -> None:
        context.prepare_tabs()
        context.click_tab(FIRST_TAB)

        for shortcut in beyond:
            _press_shortcut_without_effect(context, shortcut).require_canceled()

    return Case(f"{beyond[0].text} to {beyond[-1].text} do nothing with {len(TAB_WORDS)} tabs", run)


# The case of back and forward with text in the search box: no page has a history yet, so both have nowhere to go, move
# no caret and type nothing.
def _history_case(back: Shortcut, forward: Shortcut) -> Case:
    # Types the text and presses both shortcuts.
    def run(context: CaseContext) -> None:
        context.type_in_search(TYPED)

        for shortcut in (back, forward):
            _press_shortcut_without_effect(context, shortcut)

    return Case(f"{back.text} and {forward.text} do nothing while no page has a history", run)


# Presses the shortcut as _press_without_effect does, with the headless tests that cover it on the target's system.
def _press_shortcut_without_effect(context: CaseContext, shortcut: Shortcut) -> KeyPressRecord:
    return _press_without_effect(context, shortcut.chord,
        headless_tests(context.profile.operating_system, shortcut))


# A middle click on tab 2 closes it, the shortcut for that brings it back, and each pair of keys for the next and the
# previous tab then goes from tab to tab: twice the next one, past the last to the first, then twice the previous one,
# past the first to the last and back to tab 2. All in one app that receives each key, as the desktop app does.
def tab_keys_work_in_turn(context: CaseContext) -> None:
    system = context.profile.operating_system
    restore_tab = shortcut_for(system, ShortcutAction.RESTORE_TAB)
    check = _restore_tab(restore_tab)
    check.prepare(context)
    _press(context, restore_tab, check.require_effect)

    for next_tab, previous_tab in zip(_of_action(system, ShortcutAction.NEXT_TAB),
        _of_action(system, ShortcutAction.PREVIOUS_TAB), strict=True):
        for shortcut, index in ((next_tab, LAST_TAB), (next_tab, FIRST_TAB), (previous_tab, LAST_TAB),
            (previous_tab, MIDDLE_TAB)):
            _press(context, shortcut, _selected(shortcut, index))


# The shortcut cases of the system: one for each shortcut of an action in CHECKS, one for the digits of the tabs, one
# for the digits past the last tab and one for back and forward. Every target of the system presses the same keys, since
# a browser measures where each press went.
def shortcut_cases(system: OperatingSystem) -> tuple[Case, ...]:
    inert_by_shortcut = {inert.counterpart: inert for inert in inert_shortcuts(system)}
    single = tuple(_shortcut_case(shortcut, inert_by_shortcut.get(shortcut)) for shortcut in shortcuts(system)
        if shortcut.action in CHECKS)
    digits = _of_action(system, ShortcutAction.SELECT_TAB)
    return (*single, _digits_case(digits[:len(TAB_WORDS)], inert_by_shortcut),
        _past_the_last_tab_case(digits[len(TAB_WORDS):]),
        _history_case(shortcut_for(system, ShortcutAction.BACK), shortcut_for(system, ShortcutAction.FORWARD)))


# The shortcuts of the action on the system, in their order.
def _of_action(system: OperatingSystem, action: ShortcutAction) -> list[Shortcut]:
    return [shortcut for shortcut in shortcuts(system) if shortcut.action == action]
