from dataclasses import replace
from functools import partial
from pathlib import Path

from browsers.browser_driver import BrowserDriver
from browsers.tabbed_browser_driver import tabbed_browser_driver
from browsers.untaken_file_filter import UntakenFileFilter
from cases.damaged_settings import DAMAGED_TITLE
from cases.operating_system import OperatingSystem
from cases.shortcut_action import ShortcutAction
from cases.shortcuts import TAB_MODIFIERS, shortcuts
from driver.clock import Clock
from driver.key import Key
from driver.screen_camera import ScreenCamera
from macos.accessibility import Accessibility
from macos.accessibility_control_reader import AccessibilityControlReader
from macos.app_only_input_device import AppOnlyInputDevice
from macos.app_window import AppWindow
from macos.core_foundation import CoreFoundation
from macos.core_graphics import CoreGraphics
from macos.mac_file_dialog import mac_file_dialog
from macos.mac_window_reader import MacWindowReader
from macos.quartz_input_device import QuartzInputDevice
from macos.safari_processes import STORAGE_BLOCKED, SafariProcesses

# The seconds after each key and mouse event. Safari takes the events in their order without the longer pause of the
# desktop driver.
SAFARI_EVENT_GAP_SECONDS = 0.01

# The place among three opened addresses of the one whose tab Safari selects.
OPENED_TAB = 2

# The keys with which Safari loads the page again from its server, Reload Page From Origin in its menu.
HARD_RELOAD = (Key.COMMAND, Key.ALT, "r")

# The chords that Safari keeps with nothing to show beside a blank tab and the selected tab of the app: 2 and 9 select
# the tab of the app itself, and no tab has a number from 3 to 8.
UNSEEN_CHORDS = frozenset(shortcut.chord for shortcut in shortcuts(OperatingSystem.MACOS)
    if shortcut.action == ShortcutAction.SELECT_TAB and shortcut.tab_number != 1)


# The macOS driver of the Safari at the path, which blocks the storage of every site when blocks_storage is set. Safari
# then still runs the service worker, so .NET runs too, and the app only cannot read its settings. The camera takes the
# pictures of failed cases.
def mac_browser_driver(application: Path, blocks_storage: bool, clock: Clock, camera: ScreenCamera) -> BrowserDriver:
    core = CoreFoundation()
    accessibility = Accessibility(core, clock)
    graphics = CoreGraphics(core)
    processes = SafariProcesses(application, STORAGE_BLOCKED if blocks_storage else (), accessibility, clock)
    window = AppWindow(accessibility, core, processes)
    driver = tabbed_browser_driver(OperatingSystem.MACOS, processes,
        AccessibilityControlReader(accessibility, core, window),
        MacWindowReader(accessibility, window, graphics, processes),
        AppOnlyInputDevice(graphics, clock, accessibility, processes, SAFARI_EVENT_GAP_SECONDS),
        TAB_MODIFIERS[OperatingSystem.MACOS], window.activate, window.set_bounds, clock, camera, OPENED_TAB)
    dialog = mac_file_dialog(accessibility, core, window, QuartzInputDevice(graphics, clock), clock)
    return replace(driver, unseen_chords=UNSEEN_CHORDS, hard_reload=HARD_RELOAD, blocked_storage_title=DAMAGED_TITLE,
        describe_screen=graphics.describe_screen, file_filter=partial(UntakenFileFilter, dialog))
