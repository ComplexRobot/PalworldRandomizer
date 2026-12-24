from collections.abc import Callable

from cases.drag_kind import DragKind
from cases.entry_kind import EntryKind
from cases.kept_chords import kept_chords
from cases.key_delivery import KeyDelivery, delivery_of
from cases.key_observation import KeyObservation
from cases.key_observer import KeyObserver
from cases.key_press_record import KeyPressRecord
from cases.left_chords import PAGE_TAB_CHORD, left_chords
from cases.locators import Locators
from cases.other_window import OtherWindow
from cases.shell_snapshot import ShellSnapshot
from cases.shortcut import Chord, chord_text
from cases.strip_view import StripView
from cases.supplies import Supplies
from cases.target_profile import TargetProfile
from driver.control import Control
from driver.input_actions import InputActions
from driver.mouse_button import MouseButton
from driver.point import Point
from driver.session import Session
from driver.step_failure import StepFailure
from driver.window_state import WindowState

# The most real seconds a step waits for the app to show its reaction.
STEP_SECONDS = 10.0

# The real seconds a state must stay, so that a reaction that comes twice or late is seen.
SETTLE_SECONDS = 1.0

# The real seconds in which the menu of a browser opens, and in which it closes.
MENU_SECONDS = 1.0

# The word that prepare_tabs types into the search box of each tab, in the tabs' order, which tells the tabs apart.
TAB_WORDS = ("one", "two", "three")

# The deliveries of a chord that the browser keeps, those of one that the app leaves to it, and those of a chord that
# reaches the page.
KEPT = (KeyDelivery.INTERCEPTED,)
LEFT = (KeyDelivery.FOCUS_TAKEN,)
REACHED = (KeyDelivery.DELIVERED, KeyDelivery.DELIVERED_AND_HANDLED)


# The steps that the cases share, on one case's session on one target: reads of the app's controls and window, waits
# for their states, and the input that changes them, each step checked by what the driver reads back.
class CaseContext:
    # Works through the session on the target that the profile describes, with what its driver supplies.
    def __init__(self, session: Session, profile: TargetProfile, supplies: Supplies) -> None:
        self._session = session
        self._profile = profile
        self._supplies = supplies
        self._focus_lost_to: str | None = None
        self.key_presses: list[KeyPressRecord] = []

    # What the target is.
    @property
    def profile(self) -> TargetProfile:
        return self._profile

    # The input the case sends.
    @property
    def actions(self) -> InputActions:
        return self._session.actions

    # The other window of the driver. Fails the step when the driver supplies none.
    def other_window(self, step: str) -> OtherWindow:
        return _supplied(self._supplies.other_window, step, "another app's window")

    # Drags the value of the kind out of a window of another program, and drops it at the point. Fails the step when the
    # driver supplies no such drag.
    def drop(self, step: str, kind: DragKind, value: str, end: Point) -> None:
        drag = _supplied(self._supplies.foreign_drag, step, "a drag of another program")
        drag.drop(kind, value, self.window().bounds, end)

    # Has the browser load the page again, and returns once the app shows. Fails the step when the driver supplies no
    # way to do so.
    def reload(self, step: str) -> None:
        _supplied(self._supplies.reload, step, "a reload of the page")(self._session)

    # Runs the callback when the case ends, before the cleanups added earlier.
    def defer(self, callback: Callable[[], object]) -> None:
        self._session.defer(callback)

    # Finds controls in the app window's controls as they are now.
    def locators(self) -> Locators:
        return Locators(self._session.read_controls())

    # The strip as it is now.
    def strip(self) -> StripView:
        return self.locators().strip()

    # The strip and the selected tab's search box as they are now.
    def snapshot(self) -> ShellSnapshot:
        locators = self.locators()
        strip = locators.strip()
        search_box = locators.search_box()
        return ShellSnapshot(strip.kinds, strip.selected_index, search_box.value, search_box.caret)

    # The app window's state as it is now.
    def window(self) -> WindowState:
        return self._session.read_window()

    # Reads until accept takes the value, for at most STEP_SECONDS, and returns it.
    def wait[Value](self, step: str, expected: str, read: Callable[[], Value],
        accept: Callable[[Value], bool]) -> Value:
        return self._session.waits.wait_until(step, expected, read, accept, STEP_SECONDS)

    # Reads for SETTLE_SECONDS, fails at the first value accept does not take, and returns the last.
    def hold[Value](self, step: str, expected: str, read: Callable[[], Value],
        accept: Callable[[Value], bool]) -> Value:
        return self._session.waits.hold(step, expected, read, accept, SETTLE_SECONDS)

    # Waits for the state, then requires it to stay, so that a second reaction to one input fails the step.
    def settle[Value](self, step: str, expected: str, read: Callable[[], Value],
        accept: Callable[[Value], bool]) -> Value:
        self.wait(step, expected, read, accept)
        return self.hold(step, expected, read, accept)

    # Requires the strip and the search box to stay as they were.
    def hold_unchanged(self, step: str, before: ShellSnapshot) -> None:
        self.hold(step, f"{before!r} unchanged", self.snapshot, lambda now: now == before)

    # Clicks the plus, and waits until the strip has one tab more, the new last tab selected with an empty search box.
    def add_tab(self) -> None:
        strip = self.strip()
        count = len(strip.tabs)
        self.actions.click(strip.plus.bounds.center)
        self.wait("click the plus", f"{count + 1} tabs, the last selected with an empty search box", self.snapshot,
            lambda snapshot: (snapshot.kinds.count(EntryKind.TAB), snapshot.selected_index, snapshot.search_value)
                == (count + 1, count, ""))

    # Clicks the tab at the place, counting from 0, and requires it selected.
    def click_tab(self, index: int) -> None:
        self.actions.click(self.strip().tab(index).bounds.center)
        self.wait(f"click tab {index + 1}", f"tab {index + 1} selected", self.strip,
            lambda strip: strip.selected_index == index)

    # Clicks at the point with Control held. In a browser on a Mac, this opens a menu, which it closes again, without a
    # look at the app while the menu shows. The desktop app shows no menu.
    def control_click(self, point: Point) -> None:
        self.actions.control_click(point)

        if self._profile.is_desktop:
            return

        self._session.waits.pause(MENU_SECONDS)
        self.actions.close_menu()
        self._session.waits.pause(MENU_SECONDS)

    # Clicks into the search box unless it is focused, so that its caret stays, and requires it focused.
    def focus_search(self) -> None:
        search_box = self._search_box()

        if search_box.focused:
            return

        self.actions.click(search_box.bounds.center)
        self.wait("click into the search box", "the search box focused", self._search_box,
            lambda search_box: search_box.focused)

    # Types the text into the search box at its caret, and requires the box to hold it with the caret after it.
    def type_in_search(self, text: str) -> None:
        self.focus_search()
        self._type_at_caret(text)

    # Requires that the step left the search box with the keys, holding the value with the caret at the place, and types
    # the text there without a click.
    def type_without_click(self, step: str, value: str, caret: int, text: str) -> None:
        self.wait(step, f"the search box with the keys, holding {value!r} with the caret at {caret}", self._search_box,
            lambda search_box: (search_box.focused, search_box.value, search_box.caret) == (True, value, caret))
        self._type_at_caret(text)

    # Types the text, and requires the search box to hold it at the place of its caret, with the caret after it.
    def _type_at_caret(self, text: str) -> None:
        before = self.locators().search_box()

        if before.caret is None:
            raise StepFailure(f"type {text!r}", "the search box's caret", "no caret")

        value = before.value[:before.caret] + text + before.value[before.caret:]
        caret = before.caret + len(text)
        self.actions.type_text(text)
        self.wait(f"type {text!r}", f"the search box holding {value!r} with the caret at {caret}",
            self._search_box, lambda search_box: (search_box.value, search_box.caret) == (value, caret))

    # Builds the strip of the tabs that most cases start from: one tab per word of TAB_WORDS, the word typed into its
    # search box, and the last tab selected.
    def prepare_tabs(self) -> None:
        for index, word in enumerate(TAB_WORDS):
            if index:
                self.add_tab()

            self.type_in_search(word)

    # Requires the tab at the place among the tabs, counting from 0, selected, its search box holding the word that
    # tells which tab it is.
    def wait_selected(self, step: str, index: int, word: str) -> None:
        self.settle(step, f"tab {index + 1} selected, its search box holding {word!r}", self.snapshot,
            lambda snapshot: (snapshot.selected_index, snapshot.search_value) == (index, word))

    # Middle-clicks the tab at the place, counting from 0, and requires an Undo item in its place.
    def middle_click_tab(self, index: int) -> None:
        before = self.strip()
        tab = before.tab(index)
        kinds = tuple(EntryKind.UNDO_ITEM if entry is tab else entry.kind for entry in before.entries)
        self.actions.click(tab.bounds.center, MouseButton.MIDDLE)
        self.settle(f"middle-click tab {index + 1}", f"an Undo item in the place of tab {index + 1}", self.strip,
            lambda strip: strip.kinds == kinds)

    # The search box as it is now.
    def _search_box(self) -> Control:
        return self.locators().search_box()

    # Clicks into the search box unless it is focused, presses the chord and returns whether the app received it, so
    # that the case requires the app's reaction. The desktop app always receives it. In a browser the driver's key
    # observer measures each press, and key_presses records it. A chord the browser kept returns False when a headless
    # test named covers the app's reaction, after the strip and the search box held unchanged while the page kept the
    # focus; when the page lost it, every later press of the case fails, so that no chord goes unpressed. No observer,
    # an unknown delivery, a lost focus without a kept chord, a bad observation and a chord that went elsewhere than
    # KEPT_CHORDS says fail the step.
    def press_shortcut(self, chord: Chord, headless_tests: tuple[str, ...]) -> bool:
        if self._profile.is_desktop:
            self.focus_search()
            self.actions.press_keys(*chord)
            return True

        step = f"press {chord_text(chord)}"
        observer = self._observer(step)
        self.focus_search()
        before = self.snapshot()
        observation, delivery = self._observe(observer, chord)

        if delivery == KeyDelivery.INTERCEPTED and not headless_tests:
            raise StepFailure(step, "a headless test of the app's reaction to the key",
                f"none, and the key {delivery.value} with {observation.browser_state}: {observation.evidence}")

        self._record(chord, observation, delivery, headless_tests)

        if delivery != KeyDelivery.INTERCEPTED:
            return True

        if observation.page_focused:
            self.hold_unchanged(step, before)
        else:
            self._focus_lost_to = chord_text(chord)

        return False

    # Clicks into the search box unless it is focused, and presses the chord, which the app leaves to the browser. Fails
    # the step unless the page received it and the browser took the focus. Then shows the tab of the page again.
    def press_left_shortcut(self, chord: Chord) -> None:
        observer = self._observer(f"press {chord_text(chord)}")
        self.focus_search()
        observation, delivery = self._observe(observer, chord)
        self._record(chord, observation, delivery, ())
        self.actions.press_keys(*PAGE_TAB_CHORD)

    # Adds the press of the chord with its observation and delivery to key_presses.
    def _record(self, chord: Chord, observation: KeyObservation, delivery: KeyDelivery,
        headless_tests: tuple[str, ...]) -> None:
        self.key_presses.append(KeyPressRecord(chord_text(chord), delivery, observation.browser_state,
            observation.evidence, headless_tests))

    # The driver's key observer. Fails the step when the driver supplies none, and when the page lost the focus to a
    # chord that the browser kept.
    def _observer(self, step: str) -> KeyObserver:
        if self._focus_lost_to is not None:
            raise StepFailure(step, "the page focused for the key",
                f"the page lost the focus when the browser kept {self._focus_lost_to}")

        if self._supplies.key_observer is None:
            raise StepFailure(step, "the browser driver's measure of where the key went", "no key observer")

        return self._supplies.key_observer

    # Fails the step when the page received the last chord pressed and did not cancel it, so that the browser handled it
    # as well. Passes in the desktop app, which measures no press, and for a chord the browser kept.
    def require_canceled(self) -> None:
        if self.key_presses and self.key_presses[-1].delivery == KeyDelivery.DELIVERED_AND_HANDLED:
            press = self.key_presses[-1]
            raise StepFailure(f"press {press.chord}", "the page to cancel the key, so that the browser leaves it alone",
                press.text)

    # Presses the chord once through the observer and returns its observation and delivery. Fails the step unless the
    # browser kept a chord that KEPT_CHORDS lists for it, the page received one of LEFT_CHORDS and the browser took the
    # focus, or the page received any other chord.
    def _observe(self, observer: KeyObserver, chord: Chord) -> tuple[KeyObservation, KeyDelivery]:
        presses: list[Chord] = []

        # Presses the chord and counts the press.
        def press() -> None:
            presses.append(chord)
            self.actions.press_keys(*chord)

        observation = observer.observe(chord, press)
        delivery = delivery_of(chord, observation, len(presses))
        expected, source = self._expected_deliveries(chord_text(chord))

        if delivery in expected:
            return observation, delivery

        measured = f"{delivery.value} with {observation.browser_state or 'no browser state'}: {observation.evidence}"

        if delivery == KeyDelivery.BAD_OBSERVATION:
            measured += f" (watched {chord_text(observation.chord)}, pressed {len(presses)} times)"

        raise StepFailure(f"press {chord_text(chord)}",
            f"the key {expected[0].value} in {self._profile.browser_text}, as {source} says", measured)

    # The deliveries of the chord that pass in the target's browser, the usual one first, and the list that says so.
    def _expected_deliveries(self, chord: str) -> tuple[tuple[KeyDelivery, ...], str]:
        if chord in left_chords(self._profile):
            return LEFT, "LEFT_CHORDS"

        return KEPT if chord in kept_chords(self._profile) else REACHED, "KEPT_CHORDS"


# What the driver supplies. Fails the step when that is None, naming what is missing.
def _supplied[Supply](supply: Supply | None, step: str, name: str) -> Supply:
    if supply is None:
        raise StepFailure(step, f"{name} from the driver", "the driver supplies none")

    return supply
