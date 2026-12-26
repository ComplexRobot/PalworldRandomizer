from collections.abc import Callable

from browsers.chord_reports import ChordReports
from browsers.page_reports import PageReports
from cases.key_observation import KeyObservation
from cases.key_observer import KeyObserver
from cases.shortcut import Chord, chord_text
from driver.clock import Clock
from driver.step_failure import StepFailure
from driver.synchronizer import wait_until

# The most real seconds that the page may take to report a whole chord.
REPORT_SECONDS = 10.0

# The real seconds in which a browser that acts on a chord usually takes the focus from the page.
FOCUS_SECONDS = 0.5


# Measures where a chord goes from the page's own reports. The browser handled a chord when the page lost the focus over
# it or left its keydown to the browser. A chord that the page never saw while it kept the focus counts as kept by the
# browser only when it is one of the unseen chords, and is unknown otherwise, since the system may have dropped the key.
# The page gets REPORT_SECONDS more to lose the focus before a chord is unknown, because a slow system opens a tab late.
# A page that a chord closed may have sent no report of its end. The browser's own tabs then tell that it handled the
# chord.
class PageKeyObserver(KeyObserver):
    # Reads the reports and waits on the clock. Describe_state tells the browser's own state in words. The unseen chords
    # are those that the browser keeps with nothing to show in the state the launcher starts it in.
    def __init__(self, reports: PageReports, clock: Clock, describe_state: Callable[[], str],
        unseen_chords: frozenset[Chord]) -> None:
        self._reports = reports
        self._clock = clock
        self._describe_state = describe_state
        self._unseen_chords = unseen_chords

    # KeyObserver: presses the chord and reads the page's reports of it. Fails the step when the page does not report
    # the whole chord within REPORT_SECONDS and the browser's state is still the one before the press.
    def observe(self, chord: Chord, press: Callable[[], None]) -> KeyObservation:
        state = self._describe_state()
        before = max((report.position for report in self._reports.all()), default=(0, 0))
        press()

        try:
            self._wait_for_chord(chord, before)
        except StepFailure:
            state_after = self._describe_state()

            if state_after == state:
                raise

            seen = self._reports_of(chord, before)
            return KeyObservation(chord, state, seen.received, True, False, f"{seen!r}, and then {state_after}")

        self._clock.sleep(FOCUS_SECONDS)
        seen = self._wait_for_chord(chord, before)
        late_state = ""

        if self._handled(chord, seen) is None:
            seen = self._wait_for_lost_focus(chord, before, seen)
            late_state = f", and then {self._describe_state()}"

        return KeyObservation(chord, state, seen.received, self._handled(chord, seen), seen.focused,
            f"{seen!r}{late_state}")

    # Waits until the page reported the whole chord, and returns what it reported after the position.
    def _wait_for_chord(self, chord: Chord, before: tuple[float, int]) -> ChordReports:
        return wait_until(self._clock, f"press {chord_text(chord)}", "the page's reports of the whole chord",
            lambda: self._reports_of(chord, before), lambda seen: seen.complete, REPORT_SECONDS)

    # Waits until the page reported that it lost the focus over the chord, and returns what it reported after the
    # position, or seen when it kept the focus for REPORT_SECONDS.
    def _wait_for_lost_focus(self, chord: Chord, before: tuple[float, int], seen: ChordReports) -> ChordReports:
        try:
            return wait_until(self._clock, f"press {chord_text(chord)}", "the page's report of the lost focus",
                lambda: self._reports_of(chord, before), lambda late: late.complete and late.focus_lost, REPORT_SECONDS)
        except StepFailure:
            return seen

    # What the page reported of the chord after the position.
    def _reports_of(self, chord: Chord, before: tuple[float, int]) -> ChordReports:
        return ChordReports(chord, tuple(report for report in self._reports.all() if report.position > before))

    # Whether the browser handled the chord itself, or None when the page's reports do not tell.
    def _handled(self, chord: Chord, seen: ChordReports) -> bool | None:
        if seen.focus_lost:
            return True

        if seen.received:
            return not seen.canceled

        return True if chord in self._unseen_chords else None
