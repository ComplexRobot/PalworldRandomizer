from collections.abc import Callable

from cases.app_controls import AppControls
from cases.browser_keys import BrowserKeys
from cases.drag_kind import DragKind
from cases.entry_kind import EntryKind
from cases.headless_tests import headless_tests
from cases.key_delivery import KeyDelivery
from cases.key_press_record import KeyPressRecord
from cases.locators import Locators
from cases.other_window import OtherWindow
from cases.page_contents import PageContents
from cases.page_storage import PageStorage
from cases.shell_snapshot import ShellSnapshot
from cases.shortcut import Chord, Shortcut, chord_text
from cases.strip_view import StripView
from cases.supplies import Supplies, supplied
from cases.target_profile import TargetProfile
from driver.control import Control
from driver.input_actions import InputActions
from driver.mouse_button import MouseButton
from driver.picture import Picture
from driver.point import Point
from driver.rectangle import Rectangle
from driver.session import Session
from driver.step_failure import StepFailure
from driver.window_state import WindowState

# The most real seconds a step waits for the app to show its reaction.
STEP_LIMIT_SECONDS = 10.0

# The real seconds a state must stay, so that a reaction that comes twice or late is seen.
SETTLE_SECONDS = 1.0

# The real seconds between two reads that show whether something still moves. A browser moves a scroll with each picture
# that it draws, 60 times a second, and a busy computer leaves out some of them.
REST_SECONDS = 0.25

# The word that prepare_tabs types into the search box of each tab, in the tabs' order, which tells the tabs apart.
TAB_WORDS = ("one", "two", "three")

# The places of those tabs, counting from 0.
FIRST_TAB = 0
MIDDLE_TAB = 1
LAST_TAB = len(TAB_WORDS) - 1


# The steps that the cases share, on one case's session on one target: reads of the app's controls and window, waits
# for their states, and the input that changes them, each step checked by what the driver reads back.
class CaseContext:
    # Works through the session on the target that the profile describes, with what its driver supplies.
    def __init__(self, session: Session, profile: TargetProfile, supplies: Supplies) -> None:
        self._session = session
        self._profile = profile
        self._supplies = supplies
        self._browser_keys = None if profile.is_desktop else \
            BrowserKeys(profile, session.actions, supplies.key_observer)

    # What the target is.
    @property
    def profile(self) -> TargetProfile:
        return self._profile

    # The records of the key presses that the driver of a browser measured, in their order. None in the desktop app.
    @property
    def key_presses(self) -> tuple[KeyPressRecord, ...]:
        return () if self._browser_keys is None else self._browser_keys.records

    # The input the case sends.
    @property
    def actions(self) -> InputActions:
        return self._session.actions

    # The other window of the driver. Fails the step when the driver supplies none.
    def other_window(self, step: str) -> OtherWindow:
        return supplied(self._supplies.other_window, step, "another app's window")

    # Drags the value of the kind out of a window of another program, and drops it at the point. Fails the step when the
    # driver supplies no such drag.
    def drop(self, step: str, kind: DragKind, value: str, end: Point) -> None:
        drag = supplied(self._supplies.foreign_drag, step, "a drag of another program")
        drag.drop(kind, value, self.window().bounds, end)

    # What brings contents of the case into the page. Fails the step when the driver supplies nothing that does.
    def page_contents(self, step: str) -> PageContents:
        return supplied(self._supplies.page_contents, step, "contents for the page")

    # A picture of the area of the screen. Fails the step when the driver supplies none.
    def picture(self, step: str, area: Rectangle) -> Picture:
        return supplied(self._supplies.take_picture, step, "a picture of the screen")(area)

    # What reads the controls of the app from its page. Fails the step when the driver supplies nothing that does.
    def app_controls(self, step: str) -> AppControls:
        return supplied(self._supplies.app_controls, step, "the state of the controls from the page")

    # What changes the storage of the page. Fails the step when the driver supplies nothing that does.
    def page_storage(self, step: str) -> PageStorage:
        return supplied(self._supplies.page_storage, step, "the storage of the page")

    # Lets the app report one error with the text, whose absence at the end of the case then fails the case.
    def expect_error(self, text: str) -> None:
        self._session.waits.expect_error(text)

    # Has the browser load the page again, and returns once the app shows. Fails the step when the driver supplies no
    # way to do so.
    def reload(self) -> None:
        supplied(self._supplies.reload, "reload the page", "a reload of the page")(self._session)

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

    # Reads until accept takes the value, for at most STEP_LIMIT_SECONDS, and returns it.
    def wait[Value](self, step: str, expected: str, read: Callable[[], Value],
        accept: Callable[[Value], bool]) -> Value:
        return self._session.waits.wait_until(step, expected, read, accept, STEP_LIMIT_SECONDS)

    # Reads for SETTLE_SECONDS, fails at the first value accept does not take, and returns the last.
    def hold[Value](self, step: str, expected: str, read: Callable[[], Value],
        accept: Callable[[Value], bool]) -> Value:
        return self._session.waits.hold(step, expected, read, accept, SETTLE_SECONDS)

    # Waits for the state, then requires it to stay, so that a second reaction to one input fails the step.
    def settle[Value](self, step: str, expected: str, read: Callable[[], Value],
        accept: Callable[[Value], bool]) -> Value:
        self.wait(step, expected, read, accept)
        return self.hold(step, expected, read, accept)

    # Waits until two reads with REST_SECONDS between them give the same value, which accept takes, and returns it.
    def wait_at_rest[Value](self, step: str, expected: str, read: Callable[[], Value],
        accept: Callable[[Value], bool]) -> Value:
        return self._session.waits.wait_at_rest(step, expected, read, accept, REST_SECONDS, STEP_LIMIT_SECONDS)

    # Waits until the step left exactly one button of the name, and returns it.
    def wait_button(self, step: str, name: str) -> Control:
        button, = self.wait(step, f"one button {name!r}", lambda: self.locators().buttons(name),
            lambda buttons: len(buttons) == 1)
        return button

    # Waits until the step left exactly one button of the name, and clicks it.
    def click_button(self, step: str, name: str) -> None:
        self.actions.click(self.wait_button(step, name).bounds.center)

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
        self.wait_search_box(step, value, caret)
        self._type_at_caret(text)

    # Waits until the search box has the keys and holds the value with the caret at the place.
    def wait_search_box(self, step: str, value: str, caret: int) -> None:
        self.wait(step, f"the search box with the keys, holding {value!r} with the caret at {caret}", self._search_box,
            lambda search_box: (search_box.focused, search_box.value, search_box.caret) == (True, value, caret))

    # The text of the search box and the place of its caret. Fails the step when the driver reads no caret.
    def read_search_box(self, step: str) -> tuple[str, int]:
        search_box = self._search_box()

        if search_box.caret is None:
            raise StepFailure(step, "the search box's caret", "no caret")

        return search_box.value, search_box.caret

    # Types the text, and requires the search box to hold it at the place of its caret, with the caret after it.
    def _type_at_caret(self, text: str) -> None:
        step = f"type {text!r}"
        value, caret = self.read_search_box(step)
        self.actions.type_text(text)
        self.wait_search_box(step, value[:caret] + text + value[caret:], caret + len(text))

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

    # Requires the strip to hold the kinds, which expected puts into words, and then the tab at the place selected with
    # the word, as wait_selected does.
    def wait_strip(self, step: str, expected: str, kinds: tuple[EntryKind, ...], index: int, word: str) -> None:
        self.settle(step, expected, self.strip, lambda strip: strip.kinds == kinds)
        self.wait_selected(step, index, word)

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

    # Presses the shortcut as press_chord does, with the headless tests that cover it on the target's system.
    def press_shortcut(self, shortcut: Shortcut) -> KeyPressRecord:
        return self.press_chord(shortcut.chord, headless_tests(self._profile.operating_system, shortcut))

    # Clicks into the search box unless it is focused, presses the chord and returns the record of the press. The
    # desktop app receives each chord. In a browser BrowserKeys measures and judges the press, and the covering tests
    # are the headless ones of the app's reaction to a chord that the browser keeps. After such a chord the strip and
    # the search box must stay as they were while the page keeps the focus, and once the page lost it, every later
    # press fails.
    def press_chord(self, chord: Chord, covering_tests: tuple[str, ...]) -> KeyPressRecord:
        if self._browser_keys is None:
            self.focus_search()
            self.actions.press_keys(*chord)
            return KeyPressRecord(chord_text(chord), KeyDelivery.DELIVERED, "no browser", "not measured",
                covering_tests, True)

        step = f"press {chord_text(chord)}"
        self._browser_keys.require_page(step)
        self.focus_search()
        before = self.snapshot()
        record = self._browser_keys.press(chord, covering_tests)

        if record.kept and record.page_focused:
            self.hold_unchanged(step, before)

        return record
