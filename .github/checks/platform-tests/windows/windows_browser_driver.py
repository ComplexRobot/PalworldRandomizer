from browsers.browser_driver import BrowserDriver
from browsers.browser_program import BrowserProgram
from browsers.profile_processes import ProfileProcesses
from browsers.tabbed_browser_driver import tabbed_browser_driver
from cases.operating_system import OperatingSystem
from cases.shortcuts import TAB_MODIFIERS
from driver.clock import Clock
from driver.screen_camera import ScreenCamera
from windows import win32
from windows.windows_browser_window import WindowsBrowserWindow
from windows.windows_control_reader import WindowsControlReader
from windows.windows_input_device import WindowsInputDevice
from windows.windows_window_reader import WindowsWindowReader


# The Windows driver of the browser program, whose camera takes the pictures of failed cases. Switches this process to
# physical pixels first, as windows_target does.
def windows_browser_driver(program: BrowserProgram, clock: Clock, camera: ScreenCamera) -> BrowserDriver:
    win32.use_physical_pixels()
    processes = ProfileProcesses(program, clock)
    window = WindowsBrowserWindow(processes)
    return tabbed_browser_driver(OperatingSystem.WINDOWS, processes, WindowsControlReader(window.handle),
        WindowsWindowReader(window.handle), WindowsInputDevice(clock), TAB_MODIFIERS[OperatingSystem.WINDOWS],
        window.activate, clock, camera)
