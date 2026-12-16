from dataclasses import dataclass
from typing import Self

from cases.shortcut import Chord, Shortcut, chord_text
from driver.key import Key


# A key chord that the app must not act on, beside the shortcut that runs the action on that system, such as
# Control+T beside Command+T on the Mac.
@dataclass(frozen=True)
class InertShortcut:
    chord: Chord
    counterpart: Shortcut

    # The chord as a user reads it, such as "Control+T".
    @property
    def text(self) -> str:
        return chord_text(self.chord)

    # The chord with Key.CONTROL in the place of the counterpart's Key.COMMAND.
    @classmethod
    def on_control(cls, counterpart: Shortcut) -> Self:
        return cls(tuple(Key.CONTROL if key == Key.COMMAND else key for key in counterpart.chord), counterpart)
