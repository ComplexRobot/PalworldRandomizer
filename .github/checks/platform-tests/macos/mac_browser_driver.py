from pathlib import Path

from browsers.browser_driver import BrowserDriver
from browsers.tabbed_browser_launcher import TabbedBrowserLauncher
from cases.operating_system import OperatingSystem
from cases.shortcut_action import ShortcutAction
from cases.shortcuts import TAB_MODIFIERS, shortcut_for, shortcuts
from driver.clock import Clock
from driver.input_actions import InputActions
from driver.key import Key
from driver.screen_camera import ScreenCamera
from macos.accessibility import Accessibility
from macos.accessibility_control_reader import AccessibilityControlReader
from macos.app_kit import AppKit
from macos.app_only_input_device import AppOnlyInputDevice
from macos.app_window import AppWindow
from macos.core_foundation import CoreFoundation
from macos.core_graphics import CoreGraphics
from macos.mac_window_reader import MacWindowReader
from macos.safari_processes import STORAGE_BLOCKED, SafariProcesses

# The key with which, beside the modifier of the tabs, Safari selects its last tab.
LAST_TAB_KEY = "9"

# The seconds after each key and mouse event. Safari takes the events in their order without the longer pause of the
# desktop driver.
EVENT_GAP_SECONDS = 0.01

# The place among three opened addresses of the one whose tab Safari selects.
OPENED_TAB = 2

# The keys with which Safari loads the page again from its server, Reload Page From Origin in its menu.
HARD_RELOAD = (Key.COMMAND, Key.ALT, "r")

# The title of the toast that the app shows in a Safari that blocks the storage. Safari still runs the service worker,
# so .NET runs too, and the app cannot read its settings.
UNREADABLE_TITLE = "Settings could not be read"

# The chords that Safari keeps with nothing to show beside a blank tab and the selected tab of the app: 2 and 9 select
# the tab of the app itself, and no tab has a number from 3 to 8.
UNSEEN_CHORDS = frozenset(shortcut.chord for shortcut in shortcuts(OperatingSystem.MACOS)
    if shortcut.action == ShortcutAction.SELECT_TAB and shortcut.tab_number != 1)


# The macOS driver of the Safari at the path, which blocks the storage of every site when blocks_storage is set. The
# camera takes the pictures of failed cases.
def mac_browser_driver(application: Path, blocks_storage: bool, clock: Clock, camera: ScreenCamera) -> BrowserDriver:
    core = CoreFoundation()
    accessibility = Accessibility(core)
    graphics = CoreGraphics(core)
    processes = SafariProcesses(application, STORAGE_BLOCKED if blocks_storage else (), accessibility, clock)
    window = AppWindow(accessibility, core, processes, clock)
    window_controls = AccessibilityControlReader(accessibility, core, window)
    window_reader = MacWindowReader(accessibility, window, graphics, AppKit(), processes)
    input_device = AppOnlyInputDevice(graphics, clock, accessibility, processes, EVENT_GAP_SECONDS)
    close_tab = shortcut_for(OperatingSystem.MACOS, ShortcutAction.CLOSE_TAB)
    launcher = TabbedBrowserLauncher(processes, window_controls, window_reader,
        InputActions(input_device, window_reader), (TAB_MODIFIERS[OperatingSystem.MACOS], LAST_TAB_KEY),
        close_tab.chord, window.activate, clock, OPENED_TAB)
    return BrowserDriver(launcher, input_device, window_reader, window_controls, camera, launcher.describe_state,
        UNSEEN_CHORDS, HARD_RELOAD, UNREADABLE_TITLE)
