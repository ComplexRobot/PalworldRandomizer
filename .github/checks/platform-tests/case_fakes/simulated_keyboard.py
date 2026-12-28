from case_fakes.fault import Fault
from case_fakes.focus_place import FocusPlace
from case_fakes.simulated_keys import MODIFIERS
from case_fakes.simulated_parts import SimulatedParts
from case_fakes.simulated_shortcuts import SimulatedShortcuts
from cases.operating_system import OperatingSystem
from cases.panel_cases import SPACE
from cases.shortcuts import MARK_ALL, TAB_MODIFIERS
from driver.key import Key


# The keyboard of the simulated app: which keys are held, and to which part of the app a pressed key goes. A key that is
# no shortcut goes to the control with the keys.
class SimulatedKeyboard:
    # Starts with no key held. The system decides the shortcuts and the modifier of the key that marks a text.
    def __init__(self, parts: SimulatedParts, system: OperatingSystem, faults: frozenset[Fault]) -> None:
        self._parts = parts
        self._system = system
        self._faults = faults
        self._shortcuts = SimulatedShortcuts(parts, system, faults)
        self._held: set[Key | str] = set()

    # The held keys that change what another key does.
    @property
    def held_modifiers(self) -> frozenset[Key]:
        return frozenset(held for held in self._held if isinstance(held, Key) and held in MODIFIERS)

    # Presses the key, which does nothing while the page has no focus, and returns whether the app canceled the key's
    # default action, as it does for a shortcut alone.
    def press(self, key: Key | str) -> bool:
        if not self._parts.window.has_focus:
            return False

        self._held.add(key)

        if key in MODIFIERS:
            return False

        modifiers = self.held_modifiers
        shortcut = self._shortcuts.find((modifiers, key))

        if shortcut is None:
            self._press_in_control(key, modifiers)
            return False

        is_canceled = self._shortcuts.run(shortcut)

        if Fault.SHORTCUT_TYPES_ITS_CHARACTER in self._faults and isinstance(key, str):
            self._parts.typing.type_text(key)

        return is_canceled

    # Releases the key.
    def release(self, key: Key | str) -> None:
        self._held.discard(key)

    # Types the text into the focused text box.
    def type_text(self, text: str) -> None:
        if self._parts.window.has_focus:
            self._parts.typing.type_text(text)
            self._parts.dates.type_text(text)

    # Presses a key that is no shortcut, which closes a menu, chooses in an open dropdown, moves the keys, marks the
    # text of the search box, moves the caret, selects in the contents of the page, presses the button of a panel,
    # scrolls the Settings page or goes to _press_character.
    def _press_in_control(self, key: Key | str, modifiers: frozenset[Key]) -> None:
        parts = self._parts

        if key == Key.ESCAPE:
            parts.menu.close()
        elif key == Key.ENTER:
            parts.languages.press_enter()
            parts.dates.press_enter()
        elif key == Key.TAB:
            self._press_tab(Key.SHIFT in modifiers)
        elif key == MARK_ALL and modifiers == {TAB_MODIFIERS[self._system]}:
            parts.typing.mark_all()
            parts.dates.mark_all()
        elif key in (Key.LEFT, Key.RIGHT):
            parts.typing.move_caret(key, modifiers)
        elif key == SPACE and parts.focus.selected.panel is not None:
            parts.panel_button.press_space()
        elif (key == Key.DOWN and parts.focus.selected.shows_settings
            and Fault.DOWN_LEAVES_THE_OPENED_PAGE not in self._faults):
            parts.focus.selected.scroll_settings(1)
        elif isinstance(key, str):
            self._press_character(key, modifiers)

    # Presses the key of a character, which marks a choice of the open dropdown or types into the focused text box.
    def _press_character(self, character: str, modifiers: frozenset[Key]) -> None:
        parts = self._parts

        if parts.languages.marked_choice is not None:
            parts.languages.mark(character)
        elif parts.dates.marked is not None:
            parts.dates.mark(character)
        elif not modifiers & {Key.CONTROL, Key.COMMAND} or Key.ALT in modifiers:
            parts.typing.type_text(character.upper() if Key.SHIFT in modifiers else character)

    # Moves the keys as the Tab key does: in the open language list, else to the next text box of the Settings page.
    def _press_tab(self, back: bool) -> None:
        if self._parts.languages.focused_row is None and self._parts.focus.selected.shows_settings:
            self._parts.dates.move_on()
        else:
            self._leave_language_row(back)

    # Moves the keys from their row in the open language list to the next one, or to the one before when back is set.
    # The matching fault moves them back out of the list, into the search box, and closes it.
    def _leave_language_row(self, back: bool) -> None:
        if back and Fault.SHIFT_TAB_LEAVES_THE_LANGUAGE_LIST in self._faults:
            self._parts.languages.close()
            self._parts.focus.give(FocusPlace.SEARCH_BOX)
        else:
            self._parts.languages.move(-1 if back else 1)
