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


# What the simulated browser does with a chord.
class BrowserReaction(Enum):
    # Opens a browser tab of its own, which takes the focus from the page.
    OPEN_TAB = auto()
    # Closes the page's browser tab, which it can bring back.
    CLOSE_TAB = auto()
    # Brings back its own closed tab when it has one, which takes the focus; else the chord goes to the page.
    RESTORE_TAB = auto()
    # Keeps the chord, with nothing to show while the page's tab is its only one.
    KEEP = auto()
    # Passes the chord to the page and handles it as well, with nothing to show while the page's tab is its only one.
    SHARE = auto()


# A simulated browser around the simulated app's page, for the tests of the cases: it keeps some chords, depending on
# its own closed tabs for the restore key, and measures each press as a browser driver's KeyObserver does. Its
# chords are written for these tests after the probes' reads; no live result counts on it.
class SimulatedBrowser(InputDevice, KeyObserver):
    # Holds the app's page in the browser on the system, with one browser tab and one closed.
    def __init__(self, browser: Browser, system: OperatingSystem, app: SimulatedApp) -> None:
        self._app = app
        self._reactions = _reactions(browser, system)
        self._held: set[Key] = set()
        self.closed_tabs = 1
        self._received: bool | None = None
        self._handled: bool | None = None

    # Makes the browser react to the chord as given, in place of its table, as a browser that keeps another chord.
    def react(self, key: BrowserKey, reaction: BrowserReaction) -> None:
        self._reactions[key] = reaction

    # KeyObserver: watches the press for the page's keydown and the browser's own reaction.
    def observe(self, chord: Chord, press: Callable[[], None]) -> KeyObservation:
        state = f"{self.closed_tabs} closed browser tabs"
        self._received = None
        self._handled = None
        press()
        focused = self._app.read_window().foreground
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

    # InputDevice: passes a modifier on, and reacts to a chord's last key as the browser's table says.
    def press_key(self, key: Key | str) -> None:
        if isinstance(key, Key) and key in MODIFIERS:
            self._held.add(key)
            self._app.press_key(key)
            return

        reaction = self._reactions.get((frozenset(self._held), key))

        if reaction == BrowserReaction.RESTORE_TAB and not self.closed_tabs:
            reaction = None

        self._handled = reaction is not None
        self._received = reaction in (None, BrowserReaction.SHARE)

        if self._received:
            self._app.press_key(key)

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
        if reaction == BrowserReaction.OPEN_TAB:
            self._app.lose_focus()
        elif reaction == BrowserReaction.CLOSE_TAB:
            self.closed_tabs += 1
            self._app.lose_focus()
        elif reaction == BrowserReaction.RESTORE_TAB:
            self.closed_tabs -= 1
            self._app.lose_focus()


# The chords the browser on the system reacts to itself. Chrome brings back its own closed tab with the restore key
# only when it has one; Firefox on the Mac shares Shift+Command+] and [ with the page; Safari keeps Command+1, 2 and 9
# and passes Command+Shift+T on, as the Safari probe read.
def _reactions(browser: Browser, system: OperatingSystem) -> dict[BrowserKey, BrowserReaction]:
    mac = system == OperatingSystem.MACOS
    modifier = Key.COMMAND if mac else Key.CONTROL
    reactions = {
        (frozenset({modifier}), "t"): BrowserReaction.OPEN_TAB,
        (frozenset({modifier}), "w"): BrowserReaction.CLOSE_TAB,
        (frozenset({Key.CONTROL}), Key.TAB): BrowserReaction.KEEP,
        (frozenset({Key.CONTROL, Key.SHIFT}), Key.TAB): BrowserReaction.KEEP,
    }
    brackets = {(frozenset({Key.SHIFT, Key.COMMAND}), bracket) for bracket in "[]"} if mac else set()

    match browser:
        case Browser.CHROME:
            reactions[(frozenset({Key.CONTROL}), "1")] = BrowserReaction.KEEP
            reactions[(frozenset({modifier, Key.SHIFT}), "t")] = BrowserReaction.RESTORE_TAB
            reactions.update(dict.fromkeys(brackets, BrowserReaction.KEEP))
        case Browser.FIREFOX:
            reactions[(frozenset({modifier}), "t")] = BrowserReaction.SHARE
            reactions.update(dict.fromkeys(brackets, BrowserReaction.SHARE))
        case Browser.SAFARI:
            reactions.update(dict.fromkeys(brackets, BrowserReaction.KEEP))
            reactions.update({(frozenset({Key.COMMAND}), digit): BrowserReaction.KEEP for digit in "129"})

    return reactions
