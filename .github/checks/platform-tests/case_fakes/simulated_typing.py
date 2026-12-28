from case_fakes.fault import Fault
from case_fakes.focus_place import FocusPlace
from case_fakes.simulated_focus import SimulatedFocus
from cases.operating_system import OperatingSystem
from driver.key import Key


# The text input of the simulated app: types into the text box with the focus, moves its caret, and marks and pastes a
# text.
class SimulatedTyping:
    # Starts with no marked text. The system decides which key moves the caret by a word.
    def __init__(self, focus: SimulatedFocus, system: OperatingSystem, faults: frozenset[Fault]) -> None:
        self._focus = focus
        self._system = system
        self._faults = faults
        self._marked_text = ""

    # Types the text into the focused contents of the page, or into the focused search box at the caret or, under the
    # matching fault, at the end.
    def type_text(self, text: str) -> None:
        contents = self._focus.focused_contents

        if contents is not None:
            contents.type_text(text)

        if self._focus.focused is not FocusPlace.SEARCH_BOX:
            return

        tab = self._focus.selected

        if Fault.TYPING_IGNORES_THE_CARET in self._faults:
            tab.move_caret_to_end()

        tab.type_text(text)

    # Marks the text of the search box, which a middle click on Linux pastes unless the matching fault is planted.
    def mark_all(self) -> None:
        if Fault.MARKED_TEXT_CANNOT_BE_PASTED not in self._faults:
            self._marked_text = self._focus.selected.text

    # Types the marked text.
    def paste_marked_text(self) -> None:
        self.type_text(self._marked_text)

    # Moves the caret of the focused search box: by a word with Option on the Mac, by a character with no modifier. In
    # the focused contents of the page, Shift+Left selects one more character.
    def move_caret(self, key: Key, modifiers: frozenset[Key]) -> None:
        tab = self._focus.selected
        contents = self._focus.focused_contents

        if contents is not None and key == Key.LEFT and modifiers == {Key.SHIFT}:
            contents.select_left()

        if self._focus.focused is not FocusPlace.SEARCH_BOX:
            return

        step = -1 if key == Key.LEFT else 1
        is_by_word = modifiers == {Key.ALT} and self._system == OperatingSystem.MACOS

        if is_by_word and Fault.WORD_MOVES_BY_ONE_CHARACTER not in self._faults:
            tab.move_caret_by_word(step)
        elif is_by_word or not modifiers:
            tab.move_caret(step)
