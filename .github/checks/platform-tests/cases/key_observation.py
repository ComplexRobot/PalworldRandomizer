from dataclasses import dataclass

from cases.shortcut import Chord


# What a browser driver measured of one press of a chord in its page, the input a KeyObserver gives the cases. Each
# fact is None when the driver could not tell. The browser's state is part of each observation, since one chord can
# reach the page in one state and not in another, such as a restore key while the browser has no closed tab of its own.
@dataclass(frozen=True)
class KeyObservation:
    # The chord the driver watched, which must be the chord pressed.
    chord: Chord
    # The browser's own state when the chord was pressed, in words, such as "1 browser tab, no closed browser tab".
    browser_state: str
    # Whether the page received the chord's last key, not only its modifiers.
    page_received: bool | None
    # Whether the browser handled the chord itself, whether or not that changed anything one can see.
    browser_handled: bool | None
    # Whether the page still had the keyboard focus after the press.
    page_focused: bool | None
    # What the driver saw, in words, for the output.
    evidence: str
