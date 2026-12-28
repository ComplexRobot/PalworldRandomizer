from collections.abc import Callable

from browsers.browser_driver import BrowserDriver
from browsers.browser_processes import BrowserProcesses
from browsers.tabbed_browser_launcher import TabbedBrowserLauncher
from cases.operating_system import OperatingSystem
from cases.shortcut_action import ShortcutAction
from cases.shortcuts import shortcut_for
from driver.app_window_reader import AppWindowReader
from driver.clock import Clock
from driver.control_reader import ControlReader
from driver.input_actions import InputActions
from driver.input_device import InputDevice
from driver.key import Key
from driver.rectangle import Rectangle
from driver.screen_camera import ScreenCamera

# The key with which, beside a modifier, each browser selects its last tab.
LAST_TAB_KEY = "9"


# The driver of a browser on the system that runs in the processes. The two readers read its window, the input device
# sends it input, activate brings it to the foreground and place_window gives it bounds. The browser selects the tab at
# the index opened_tab as it opens three, and its last tab with the modifier. The camera takes the pictures of failed
# cases.
def tabbed_browser_driver(operating_system: OperatingSystem, processes: BrowserProcesses,
    window_controls: ControlReader, window_reader: AppWindowReader, input_device: InputDevice,
    last_tab_modifier: Key, activate: Callable[[], None], place_window: Callable[[Rectangle], None], clock: Clock,
    camera: ScreenCamera, opened_tab: int = 0) -> BrowserDriver:
    close_tab = shortcut_for(operating_system, ShortcutAction.CLOSE_TAB)
    launcher = TabbedBrowserLauncher(processes, window_controls, window_reader,
        InputActions(input_device, window_reader), (last_tab_modifier, LAST_TAB_KEY), close_tab.chord, activate, clock,
        opened_tab)
    return BrowserDriver(launcher, input_device, window_reader, window_controls, camera, launcher.describe_state,
        frozenset(), place_window)
