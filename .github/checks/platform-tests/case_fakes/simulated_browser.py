from collections.abc import Callable, Mapping

from case_fakes.browser_reaction import BrowserReaction
from case_fakes.key_press import KeyPress
from case_fakes.passing_input_device import PassingInputDevice
from case_fakes.simulated_app import SimulatedApp
from case_fakes.simulated_keys import MODIFIERS
from cases.browser import Browser
from cases.key_observation import KeyObservation
from cases.key_observer import KeyObserver
from cases.operating_system import OperatingSystem
from cases.shortcut import Chord
from cases.shortcuts import RELOAD_KEY
from driver.key import Key

# The state of the simulated browser at its start, in the words of its observations.
START_STATE = "2 browser tabs, 1 closed"

# The digits that Safari keeps with Command and nothing to show, since they select the page's own tab, the last of two,
# or none.
UNSEEN_DIGITS = "23456789"


# A simulated browser around the simulated app's page, for the tests of the cases: it keeps some chords, depending on
# its own closed tabs for the restore key, and measures each press as a browser driver's KeyObserver does. Each start of
# the app starts the browser afresh as TabbedBrowserLauncher does: a blank tab, then the page's tab, which is selected,
# and the closed tabs. Its chords are written for these tests after the probes' reads; no live result counts on it.
class SimulatedBrowser(PassingInputDevice, KeyObserver):
    # Holds the app's page in the browser on the system, with as many closed tabs at each start as told. The changed
    # reactions replace those of its table, as in a browser that keeps another chord.
    def __init__(self, browser: Browser, system: OperatingSystem, app: SimulatedApp,
        changed_reactions: Mapping[KeyPress, BrowserReaction], closed_tabs_at_start: int) -> None:
        super().__init__(app)
        self._app = app
        self._reactions = {**_reactions(browser, system), **changed_reactions}
        self._closed_tabs_at_start = closed_tabs_at_start
        self._held: set[Key] = set()
        self._received: bool | None = None
        self._handled: bool | None = None
        self._open()
        app.when_started(self._open)

    # Opens the browser's tabs.
    def _open(self) -> None:
        self._tabs = 2
        self._closed_tabs = self._closed_tabs_at_start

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

    # InputDevice: passes a modifier on, and reacts to a chord's last key as the browser's table says.
    def press_key(self, key: Key | str) -> None:
        if isinstance(key, Key) and key in MODIFIERS:
            self._held.add(key)
            super().press_key(key)
            return

        reaction = self._reactions.get((frozenset(self._held), key))

        if reaction == BrowserReaction.RESTORE_TAB and not self._closed_tabs:
            reaction = None

        self._received = reaction in (None, BrowserReaction.SWITCH_TAB_UNLESS_CANCELED)

        if self._received:
            super().press_key(key)

        self._handled = not (self._received and self._app.canceled_key)

        if self._handled:
            self._react(reaction)

    # InputDevice: passes the release to the page.
    def release_key(self, key: Key | str) -> None:
        if isinstance(key, Key):
            self._held.discard(key)

        super().release_key(key)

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
# only when it has one. Safari, the one browser here on the Mac, keeps Shift+Command+] and [ and Command+1 to 9, of
# which only 1 selects another tab than the page's own, the last of two, and passes Command+Shift+T on, as its probes
# read.
def _reactions(browser: Browser, system: OperatingSystem) -> dict[KeyPress, BrowserReaction]:
    modifier = Key.COMMAND if system == OperatingSystem.MACOS else Key.CONTROL
    reactions = {
        (frozenset({modifier}), "t"): BrowserReaction.OPEN_TAB,
        (frozenset({modifier}), "w"): BrowserReaction.CLOSE_TAB,
        (frozenset({modifier}), RELOAD_KEY): BrowserReaction.RELOAD,
        (frozenset({Key.CONTROL}), Key.TAB): BrowserReaction.SWITCH_TAB,
        (frozenset({Key.CONTROL, Key.SHIFT}), Key.TAB): BrowserReaction.SWITCH_TAB,
    }

    match browser:
        case Browser.CHROME:
            reactions[(frozenset({modifier, Key.SHIFT}), "t")] = BrowserReaction.RESTORE_TAB
        case Browser.SAFARI:
            reactions.update({(frozenset({Key.SHIFT, Key.COMMAND}), bracket): BrowserReaction.SWITCH_TAB
                for bracket in "[]"})
            reactions[(frozenset({Key.COMMAND}), "1")] = BrowserReaction.SWITCH_TAB
            reactions.update({(frozenset({Key.COMMAND}), digit): BrowserReaction.KEEP for digit in UNSEEN_DIGITS})

    return reactions
