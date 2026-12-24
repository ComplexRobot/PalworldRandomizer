from enum import Enum

from cases.key_observation import KeyObservation
from cases.shortcut import Chord


# Where a pressed chord went, as delivery_of reads a KeyObservation.
class KeyDelivery(Enum):
    # The page received the chord and the browser left it alone: the app's expected reaction applies.
    DELIVERED = "delivered to the page"
    # The page received the chord and the browser handled it as well: the app's expected reaction still applies.
    DELIVERED_AND_HANDLED = "delivered to the page and handled by the browser as well"
    # The browser kept the chord and the page never received it: a headless test covers the app's reaction.
    INTERCEPTED = "kept by the browser"
    # The page received the chord and the browser took the focus from it, as when it goes to another tab of its own.
    FOCUS_TAKEN = "delivered to the page, and the browser took the focus"
    # The page lost the keyboard focus while the browser left the chord alone.
    FOCUS_LOST = "the page lost the focus"
    # The driver could not tell where the chord went, or it reached neither the page nor the browser.
    UNKNOWN = "unknown"
    # The observation contradicts the press: another chord, no browser state, or not exactly one press.
    BAD_OBSERVATION = "a bad observation"


# Reads where the chord went from the observation of it, made over the given number of presses. Only a page that
# received nothing while the browser handled the chord counts as kept by the browser.
def delivery_of(chord: Chord, observation: KeyObservation, presses: int) -> KeyDelivery:
    if presses != 1 or observation.chord != chord or not observation.browser_state.strip():
        return KeyDelivery.BAD_OBSERVATION

    received, handled, focused = observation.page_received, observation.browser_handled, observation.page_focused

    if received is None or handled is None or focused is None:
        return KeyDelivery.UNKNOWN

    if not received and handled:
        return KeyDelivery.INTERCEPTED

    if not focused:
        return KeyDelivery.FOCUS_TAKEN if handled else KeyDelivery.FOCUS_LOST

    if not received:
        return KeyDelivery.UNKNOWN

    return KeyDelivery.DELIVERED_AND_HANDLED if handled else KeyDelivery.DELIVERED
