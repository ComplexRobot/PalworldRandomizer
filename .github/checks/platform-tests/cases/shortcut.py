from dataclasses import dataclass

from cases.shortcut_action import ShortcutAction
from driver.key import Key

type Chord = tuple[Key | str, ...]


# A key chord, pressed in its order, and the action it runs. Tab number is the tab a SELECT_TAB chord selects,
# counting the tabs from 1, and None for every other action.
@dataclass(frozen=True)
class Shortcut:
    chord: Chord
    action: ShortcutAction
    tab_number: int | None = None

    # The chord as a user reads it, such as "Shift+Command+]".
    @property
    def text(self) -> str:
        return chord_text(self.chord)


# The chord as a user reads it, such as "Shift+Command+]".
def chord_text(chord: Chord) -> str:
    return "+".join(key.value if isinstance(key, Key) else key.upper() for key in chord)
