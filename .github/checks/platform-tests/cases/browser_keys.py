from cases.kept_chords import kept_chords
from cases.key_delivery import KeyDelivery, delivery_of
from cases.key_observer import KeyObserver
from cases.key_press_record import KeyPressRecord
from cases.shortcut import Chord, chord_text
from cases.supplies import supplied
from cases.target_profile import TargetProfile
from driver.input_actions import InputActions
from driver.step_failure import StepFailure

# The deliveries of a chord that the browser keeps, and those of a chord that reaches the page.
KEPT = (KeyDelivery.KEPT,)
REACHED = (KeyDelivery.DELIVERED, KeyDelivery.DELIVERED_AND_HANDLED)


# The key presses of one case in a browser: presses each chord as the driver's key observer measures it, judges where it
# went by KEPT_CHORDS and keeps a record of it.
class BrowserKeys:
    # Presses with the actions in the browser that the profile describes. The observer is None when the driver supplies
    # none, which fails each press.
    def __init__(self, profile: TargetProfile, actions: InputActions, observer: KeyObserver | None) -> None:
        self._profile = profile
        self._actions = actions
        self._observer = observer
        self._records: list[KeyPressRecord] = []

    # The records of the presses, in their order.
    @property
    def records(self) -> tuple[KeyPressRecord, ...]:
        return tuple(self._records)

    # Fails the step when the page lost the focus to the last chord, which the browser kept, so that no chord goes
    # unpressed.
    def require_page(self, step: str) -> None:
        if self._records and not self._records[-1].page_focused:
            raise StepFailure(step, "the page focused for the key",
                f"the page lost the focus when the browser kept {self._records[-1].chord}")

    # Presses the chord once in the focused page and returns the record of it. Fails the step without an observer, and
    # unless the browser kept a chord that KEPT_CHORDS lists for it or the page received any other chord. Fails it also
    # when the browser kept the chord and no headless test covers the app's reaction to it.
    def press(self, chord: Chord, headless_tests: tuple[str, ...]) -> KeyPressRecord:
        step = f"press {chord_text(chord)}"
        observer = supplied(self._observer, step, "a measure of where the key went")
        presses: list[Chord] = []

        # Presses the chord and counts the press.
        def press() -> None:
            presses.append(chord)
            self._actions.press_keys(*chord)

        observation = observer.observe(chord, press)
        delivery = delivery_of(chord, observation, len(presses))
        expected = KEPT if chord_text(chord) in kept_chords(self._profile) else REACHED
        measured = f"{delivery.value} with {observation.browser_state or 'no browser state'}: {observation.evidence}"

        if delivery == KeyDelivery.BAD_OBSERVATION:
            measured += f" (watched {chord_text(observation.chord)}, pressed {len(presses)} times)"

        if delivery not in expected:
            raise StepFailure(step, f"the key {expected[0].value} in {self._profile.browser_text}, as KEPT_CHORDS says",
                measured)

        if delivery == KeyDelivery.KEPT and not headless_tests:
            raise StepFailure(step, "a headless test of the app's reaction to the key",
                f"none, and the key {measured}")

        record = KeyPressRecord(chord_text(chord), delivery, observation.browser_state, observation.evidence,
            headless_tests, observation.page_focused is True)
        self._records.append(record)
        return record
