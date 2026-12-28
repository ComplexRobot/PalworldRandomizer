from dataclasses import replace
from functools import partial

from browsers.browser_driver import BrowserDriver
from browsers.browser_program import BrowserProgram
from browsers.keyed_file_filter import KeyedFileFilter
from browsers.profile_processes import ProfileProcesses
from browsers.tabbed_browser_driver import tabbed_browser_driver
from cases.operating_system import OperatingSystem
from driver.clock import Clock
from driver.key import Key
from driver.screen_camera import ScreenCamera
from linux.accessible_windows import AccessibleWindows
from linux.app_windows import AppWindows
from linux.atspi_control_reader import AtspiControlReader
from linux.linux_browser_window import LinuxBrowserWindow
from linux.x11_window_reader import X11WindowReader
from linux.x_server import XServer
from linux.xtest_input_device import XTestInputDevice


# The Linux driver of the browser program, which selects its last tab with the modifier, for a session with the window
# manager xfwm4. The camera takes the pictures of failed cases.
def linux_browser_driver(server: XServer, program: BrowserProgram, last_tab_modifier: Key, clock: Clock,
    camera: ScreenCamera) -> BrowserDriver:
    windows = AppWindows(server)
    accessible_windows = AccessibleWindows()
    processes = ProfileProcesses(program, clock)
    window = LinuxBrowserWindow(processes, windows, accessible_windows)
    driver = tabbed_browser_driver(OperatingSystem.LINUX, processes, AtspiControlReader(accessible_windows, window),
        X11WindowReader(server, windows, window), XTestInputDevice(server, clock), last_tab_modifier, window.activate,
        window.place, clock, camera)
    return replace(driver, file_filter=partial(KeyedFileFilter, all_files_key=program.all_files_key))
