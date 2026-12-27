from collections.abc import Callable, Mapping
from pathlib import Path

from browsers.browser_launcher import BrowserLauncher
from browsers.browser_processes import BrowserProcesses
from browsers.page_control_reader import controls_outside_page
from cases.shortcut import Chord
from driver.clock import Clock
from driver.control import Control
from driver.control_reader import ControlReader
from driver.driver_error import DriverError
from driver.input_actions import InputActions
from driver.repeated_event import RepeatedEvent
from driver.role import Role
from driver.synchronizer import wait_until
from driver.window_reader import WindowReader

BLANK_PAGE = "about:blank"

# The page of the tab that the launcher closes, and its title. A browser keeps no closed tab that showed a blank page.
CLOSED_PAGE = Path(__file__).resolve().with_name("ClosedPage.html")
CLOSED_TITLE = "Closed tab"

TAB_LIMIT_SECONDS = 60

# The seconds after which the keys for the last tab go out again while another tab is selected.
SELECT_REPEAT_SECONDS = 2


# Starts a browser as a user has it with a blank tab first, the address in the last tab, which is selected, and one
# closed tab. The entries of KEPT_CHORDS hold in this state, and a key that the page fails to cancel then leaves the
# page. One command opens every tab, because Firefox may open a window in place of a tab for an address that a second
# command hands to it. The browser's own keys then select and close the tab to close. It reads each step from the tabs
# that the browser shows.
class TabbedBrowserLauncher(BrowserLauncher):
    # Runs the processes, reads the browser's window with the two readers, selects the last tab and closes a tab with
    # the chords through the actions, brings the window to the foreground with activate and waits on the clock. The
    # browser selects the tab at the index opened_tab as it opens the three.
    def __init__(self, processes: BrowserProcesses, window_controls: ControlReader, window_reader: WindowReader,
        actions: InputActions, last_tab_chord: Chord, close_chord: Chord, activate: Callable[[], None],
        clock: Clock, opened_tab: int = 0) -> None:
        self._processes = processes
        self._window_controls = window_controls
        self._window_reader = window_reader
        self._actions = actions
        self._last_tab_chord = last_tab_chord
        self._close_chord = close_chord
        self._activate = activate
        self._clock = clock
        self._opened_tab = opened_tab

    # BrowserLauncher: opens the blank tab, the address and the tab to close, then closes the last one, whose neighbor
    # the browser selects. Presses the keys for the last tab again when the browser took only a part of them, but never
    # the keys that close a tab, which would close one more.
    def open(self, address: str) -> None:
        self._processes.start(BLANK_PAGE, address, CLOSED_PAGE.as_uri())
        self._wait_for_tabs("start the browser", 3, self._opened_tab)
        selection = RepeatedEvent(self._clock, lambda: self._actions.press_keys(*self._last_tab_chord),
            SELECT_REPEAT_SECONDS)
        selection.send()
        self._wait_for_tabs("select the tab to close", 3, 2, CLOSED_TITLE, selection.send)
        self._actions.press_keys(*self._close_chord)
        self._wait_for_tabs("close the tab", 2, 1)

    # Opens the address alone in a window of the width and the height. The window has no tabs and can be smaller than
    # one with tabs. Only Chrome has such windows.
    def open_alone(self, address: str, width: int, height: int) -> None:
        self._processes.start(f"--app={address}", f"--window-size={width},{height}")
        wait_until(self._clock, "start the browser", "its window in the foreground", self._is_in_foreground,
            lambda is_in_foreground: is_in_foreground, TAB_LIMIT_SECONDS, self._check_running)

    # BrowserLauncher: whether the browser still runs.
    def is_running(self) -> bool:
        return self._processes.is_running()

    # BrowserLauncher: the output and the logs of the browser.
    def logs(self) -> Mapping[str, str]:
        return self._processes.logs()

    # BrowserLauncher: closes the windows of the browser.
    def close(self) -> None:
        self._processes.stop()

    # The browser's own tabs in words, such as "2 browser tabs".
    def describe_state(self) -> str:
        return f"{len(self._tabs())} browser tabs"

    # Waits until the browser is in the foreground and shows the number of tabs, the one at the index selected and its
    # name holding the title. Calls select after each read that shows another one of them selected. Fails the step when
    # that takes longer than TAB_LIMIT_SECONDS or the browser exits.
    def _wait_for_tabs(self, step: str, count: int, index: int, title: str = "",
        select: Callable[[], None] = lambda: None) -> None:
        # The tabs of the browser in the foreground. Calls select when another one than the awaited one is selected.
        def read_tabs() -> tuple[Control, ...]:
            tabs = self._tabs_in_foreground()

            if len(tabs) == count and not tabs[index].selected and any(tab.selected for tab in tabs):
                select()

            return tabs

        wait_until(self._clock, step, f"{count} browser tabs, tab {index + 1} selected and named {title!r}", read_tabs,
            lambda tabs: len(tabs) == count and tabs[index].selected and title in tabs[index].name, TAB_LIMIT_SECONDS,
            self._check_running)

    # The browser's tabs when its window is in the foreground after they were read, else none.
    def _tabs_in_foreground(self) -> tuple[Control, ...]:
        tabs = self._tabs()
        return tabs if self._is_in_foreground() else ()

    # Whether the window of the browser is in the foreground. Asks for the foreground when another window has it.
    def _is_in_foreground(self) -> bool:
        if self._window_reader.read_window().foreground:
            return True

        self._activate()
        return False

    # The browser's own tabs in their order, without the tabs that the page shows.
    def _tabs(self) -> tuple[Control, ...]:
        return tuple(control for control in controls_outside_page(self._window_controls.read_controls())
            if control.role == Role.TAB)

    # Fails when the browser does not run.
    def _check_running(self) -> None:
        if not self.is_running():
            raise DriverError("the browser exited during its start")
