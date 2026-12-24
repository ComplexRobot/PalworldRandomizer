from collections.abc import Callable
from enum import Enum, auto

from case_fakes.simulated_app import MODIFIERS, SimulatedApp
from cases.browser import Browser
from cases.key_observation import KeyObservation
from cases.key_observer import KeyObserver
from cases.operating_system import OperatingSystem
from cases.shortcut import Chord
from driver.input_device import InputDevice
from driver.key import Key
from driver.mouse_button import MouseButton
from driver.point import Point

# A chord as the simulated browser reads it: the modifiers held and the last key.
type BrowserKey = tuple[frozenset[Key], Key | str]

# The chord with which Firefox on the Mac shows its last tab, which is the page's.
LAST_TAB: BrowserKey = (frozenset({Key.COMMAND}), "9")


# What the simulated browser does with a chord.
class BrowserReaction(Enum):
    # Opens a browser tab of its own, which takes the focus from the page.
    OPEN_TAB = auto()
    # Closes the page's browser tab, which it can bring back, and shows another tab, which takes the focus.
    CLOSE_TAB = auto()
    # Brings back its own closed tab when it has one, which takes the focus; else the chord goes to the page.
    RESTORE_TAB = auto()
    # Shows its other tab, which takes the focus from the page.
    SWITCH_TAB = auto()
    # Passes the chord to the page, and shows its other tab when the page did not cancel the key.
    SWITCH_TAB_UNLESS_CANCELED = auto()
    # Passes the chord to the page, and shows its other tab also when the page canceled the key.
    SWITCH_TAB_AFTER_THE_PAGE = auto()
    # Keeps the chord with nothing to show, as a key that selects the tab that is already selected.
    KEEP = auto()
    # Loads the page again, which keeps the focus.
    RELOAD = auto()


# A simulated browser around the simulated app's page, for the tests of the cases: it keeps some chords, depending on
# its own closed tabs for the restore key, and measures each press as a browser driver's KeyObserver does. Each start of
# the app starts the browser afresh as BrowserLauncher does: a blank tab, then the page's tab, which is selected, and
# one closed tab. Its chords are written for these tests after the probes' reads; no live result counts on it.
class SimulatedBrowser(InputDevice, KeyObserver):
    # Holds the app's page in the browser on the system.
    def __init__(self, browser: Browser, system: OperatingSystem, app: SimulatedApp) -> None:
        self._app = app
        self._reactions = _reactions(browser, system)
        self._held: set[Key] = set()
        self.closed_tabs_at_start = 1
        self._received: bool | None = None
        self._handled: bool | None = None
        self._open()
        app.when_started(self._open)

    # Opens the browser's tabs.
    def _open(self) -> None:
        self._tabs = 2
        self._closed_tabs = self.closed_tabs_at_start

    # Makes the browser react to the chord as given, in place of its table, as a browser that keeps another chord.
    def react(self, key: BrowserKey, reaction: BrowserReaction) -> None:
        self._reactions[key] = reaction

    # KeyObserver: watches the press for the page's keydown and the browser's own reaction.
    def observe(self, chord: Chord, press: Callable[[], None]) -> KeyObservation:
        state = f"{self._tabs} browser tabs, {self._closed_tabs} closed"
        self._received = None
        self._handled = None
        press()
        focused = self._app.has_focus
        evidence = (f"keydown {'seen' if self._received else 'not seen'} in the page, "
            f"browser {'handled' if self._handled else 'left'} the key")
        return KeyObservation(chord, state, self._received, self._handled, focused, evidence)

    # InputDevice: passes the move to the page.
    def move_pointer(self, point: Point) -> None:
        self._app.move_pointer(point)

    # InputDevice: passes the click to the page.
    def click(self, button: MouseButton, count: int) -> None:
        self._app.click(button, count)

    # InputDevice: passes the press to the page.
    def press_button(self, button: MouseButton) -> None:
        self._app.press_button(button)

    # InputDevice: passes the release to the page.
    def release_button(self, button: MouseButton) -> None:
        self._app.release_button(button)

    # InputDevice: passes a modifier on, and reacts to a chord's last key as the browser's table says. While another tab
    # shows, LAST_TAB shows the page's tab again.
    def press_key(self, key: Key | str) -> None:
        if isinstance(key, Key) and key in MODIFIERS:
            self._held.add(key)
            self._app.press_key(key)
            return

        chord = (frozenset(self._held), key)

        if chord == LAST_TAB and not self._app.has_focus:
            self._app.regain_focus()
            return

        reaction = self._reactions.get(chord)

        if reaction == BrowserReaction.RESTORE_TAB and not self._closed_tabs:
            reaction = None

        self._received = reaction in (None, BrowserReaction.SWITCH_TAB_UNLESS_CANCELED,
            BrowserReaction.SWITCH_TAB_AFTER_THE_PAGE)

        if self._received:
            self._app.press_key(key)

        self._handled = (reaction == BrowserReaction.SWITCH_TAB_AFTER_THE_PAGE
            or not (self._received and self._app.canceled_key))

        if self._handled:
            self._react(reaction)

    # InputDevice: passes the release to the page.
    def release_key(self, key: Key | str) -> None:
        if isinstance(key, Key):
            self._held.discard(key)

        self._app.release_key(key)

    # InputDevice: passes the text to the page.
    def type_text(self, text: str) -> None:
        self._app.type_text(text)

    # Acts on the browser's own reaction to a chord.
    def _react(self, reaction: BrowserReaction | None) -> None:
        if reaction in (None, BrowserReaction.KEEP):
            return

        if reaction == BrowserReaction.RELOAD:
            self._app.reload()
            return

        if reaction == BrowserReaction.OPEN_TAB:
            self._tabs += 1
        elif reaction == BrowserReaction.CLOSE_TAB:
            self._tabs -= 1
            self._closed_tabs += 1
        elif reaction == BrowserReaction.RESTORE_TAB:
            self._tabs += 1
            self._closed_tabs -= 1

        self._app.lose_focus()


# The chords the browser on the system reacts to itself. Chrome brings back its own closed tab with the restore key
# only when it has one; Firefox on the Mac passes Shift+Command+] and [ to the page and acts on them as well; Safari
# keeps Command+1 to 9, of which only 1 selects another tab than the page's own, the last of two, and passes
# Command+Shift+T on, as its probes read.
def _reactions(browser: Browser, system: OperatingSystem) -> dict[BrowserKey, BrowserReaction]:
    mac = system == OperatingSystem.MACOS
    modifier = Key.COMMAND if mac else Key.CONTROL
    reactions = {
        (frozenset({modifier}), "t"): BrowserReaction.OPEN_TAB,
        (frozenset({modifier}), "w"): BrowserReaction.CLOSE_TAB,
        (frozenset({modifier}), "r"): BrowserReaction.RELOAD,
        (frozenset({Key.CONTROL}), Key.TAB): BrowserReaction.SWITCH_TAB,
        (frozenset({Key.CONTROL, Key.SHIFT}), Key.TAB): BrowserReaction.SWITCH_TAB,
    }
    brackets = {(frozenset({Key.SHIFT, Key.COMMAND}), bracket) for bracket in "[]"} if mac else set()

    match browser:
        case Browser.CHROME:
            reactions[(frozenset({modifier, Key.SHIFT}), "t")] = BrowserReaction.RESTORE_TAB
            reactions.update(dict.fromkeys(brackets, BrowserReaction.SWITCH_TAB))
        case Browser.FIREFOX:
            reactions.update(dict.fromkeys(brackets, BrowserReaction.SWITCH_TAB_AFTER_THE_PAGE))
        case Browser.SAFARI:
            reactions.update(dict.fromkeys(brackets, BrowserReaction.SWITCH_TAB))
            reactions[(frozenset({Key.COMMAND}), "1")] = BrowserReaction.SWITCH_TAB
            reactions.update({(frozenset({Key.COMMAND}), digit): BrowserReaction.KEEP for digit in "23456789"})

    return reactions
