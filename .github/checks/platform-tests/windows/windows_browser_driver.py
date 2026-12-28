from dataclasses import replace
from functools import partial

from browsers.browser_driver import BrowserDriver
from browsers.browser_program import BrowserProgram
from browsers.listed_file_filter import ListedFileFilter
from browsers.profile_processes import ProfileProcesses
from browsers.tabbed_browser_driver import tabbed_browser_driver
from cases.operating_system import OperatingSystem
from cases.shortcuts import TAB_MODIFIERS
from driver.clock import Clock
from driver.screen_camera import ScreenCamera
from windows import win32
from windows.file_holders import file_holders
from windows.windows_browser_file_dialog import WindowsBrowserFileDialog
from windows.windows_browser_window import WindowsBrowserWindow
from windows.windows_control_reader import WindowsControlReader
from windows.windows_file_dialog import windows_file_dialog
from windows.windows_input_device import WindowsInputDevice
from windows.windows_window_reader import WindowsWindowReader


# The Windows driver of the browser program, whose camera takes the pictures of failed cases. Switches this process to
# physical pixels first, as windows_target does. Knows the file dialog by the window that owns it, because Firefox opens
# it in a process of its own.
def windows_browser_driver(program: BrowserProgram, clock: Clock, camera: ScreenCamera) -> BrowserDriver:
    win32.use_physical_pixels()
    processes = ProfileProcesses(program, clock, file_holders)
    window = WindowsBrowserWindow(processes)
    device = WindowsInputDevice(clock)
    dialog = windows_file_dialog(lambda handle: win32.owner_of(handle) in window.handles(), device, clock,
        program.all_files_key)
    driver = tabbed_browser_driver(OperatingSystem.WINDOWS, processes, WindowsControlReader(window.handle),
        WindowsWindowReader(window.handle), device, TAB_MODIFIERS[OperatingSystem.WINDOWS], window.activate,
        window.place, clock, camera)
    return replace(driver, file_dialog=partial(WindowsBrowserFileDialog, dialog.choose, dialog.wait_for_close),
        file_filter=partial(ListedFileFilter, dialog))
