from browsers.browser_driver import BrowserDriver
from browsers.browser_program import BrowserProgram
from browsers.profile_processes import ProfileProcesses
from browsers.tabbed_browser_launcher import TabbedBrowserLauncher
from cases.operating_system import OperatingSystem
from cases.shortcut_action import ShortcutAction
from cases.shortcuts import TAB_MODIFIERS, shortcut_for
from driver.clock import Clock
from driver.input_actions import InputActions
from driver.screen_camera import ScreenCamera
from windows import win32
from windows.windows_browser_window import WindowsBrowserWindow
from windows.windows_control_reader import WindowsControlReader
from windows.windows_input_device import WindowsInputDevice
from windows.windows_window_reader import WindowsWindowReader

# The key with which, beside the modifier of the tabs, both browsers select their last tab.
LAST_TAB_KEY = "9"


# The Windows driver of the browser program, whose camera takes the pictures of failed cases. Switches this process to
# physical pixels first, as windows_target does.
def windows_browser_driver(program: BrowserProgram, clock: Clock, camera: ScreenCamera) -> BrowserDriver:
    win32.use_physical_pixels()
    processes = ProfileProcesses(program, clock)
    window = WindowsBrowserWindow(processes)
    window_controls = WindowsControlReader(window.handle)
    window_reader = WindowsWindowReader(window.handle)
    input_device = WindowsInputDevice(clock)
    close_tab = shortcut_for(OperatingSystem.WINDOWS, ShortcutAction.CLOSE_TAB)
    launcher = TabbedBrowserLauncher(processes, window_controls, window_reader,
        InputActions(input_device, window_reader), (TAB_MODIFIERS[OperatingSystem.WINDOWS], LAST_TAB_KEY),
        close_tab.chord, window.activate, clock)
    return BrowserDriver(launcher, input_device, window_reader, window_controls, camera, launcher.describe_state,
        frozenset())
