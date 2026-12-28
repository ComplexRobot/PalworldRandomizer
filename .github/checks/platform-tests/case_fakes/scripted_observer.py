from collections.abc import Callable

from cases.key_observation import KeyObservation
from cases.key_observer import KeyObserver
from cases.shortcut import Chord


# A key observer that presses the given number of times and reports the observation it was given.
class ScriptedObserver(KeyObserver):
    # Reports the observation after the presses.
    def __init__(self, observation: KeyObservation, presses: int = 1) -> None:
        self._observation = observation
        self._presses = presses

    # KeyObserver: presses as scripted and reports the scripted observation.
    def observe(self, chord: Chord, press: Callable[[], None]) -> KeyObservation:
        for _ in range(self._presses):
            press()

        return self._observation
