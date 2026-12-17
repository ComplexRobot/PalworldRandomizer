from abc import ABC, abstractmethod
from collections.abc import Callable

from cases.key_observation import KeyObservation
from cases.shortcut import Chord


# The browser driver's measure of where a chord goes in the browser's state at the time of the press. The cases need
# it on every browser target, since a browser keeps some chords for itself, and which ones can change with its state.
# How a driver measures is its own business; it adds nothing to the app.
class KeyObserver(ABC):
    # Starts to watch, calls press exactly once, which presses the chord in the focused page, and returns what the
    # driver measured of that press.
    @abstractmethod
    def observe(self, chord: Chord, press: Callable[[], None]) -> KeyObservation:
        pass
