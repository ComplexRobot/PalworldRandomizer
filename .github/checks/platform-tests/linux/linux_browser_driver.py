from browsers.browser_driver import BrowserDriver
from browsers.browser_program import BrowserProgram
from browsers.profile_processes import ProfileProcesses
from browsers.tabbed_browser_launcher import TabbedBrowserLauncher
from cases.operating_system import OperatingSystem
from cases.shortcut import Chord
from cases.shortcut_action import ShortcutAction
from cases.shortcuts import shortcut_for
from driver.clock import Clock
from driver.input_actions import InputActions
from driver.screen_camera import ScreenCamera
from linux.accessible_frames import AccessibleFrames
from linux.app_windows import AppWindows
from linux.atspi_control_reader import AtspiControlReader
from linux.linux_browser_window import LinuxBrowserWindow
from linux.x11_window_reader import X11WindowReader
from linux.x_server import XServer
from linux.xtest_input_device import XTestInputDevice


# The Linux driver of the browser program, which selects its last tab with the chord, for a session with the window
# manager xfwm4. The camera takes the pictures of failed cases.
def linux_browser_driver(server: XServer, program: BrowserProgram, last_tab_chord: Chord, clock: Clock,
    camera: ScreenCamera) -> BrowserDriver:
    windows = AppWindows(server)
    frames = AccessibleFrames()
    processes = ProfileProcesses(program, clock)
    window = LinuxBrowserWindow(processes, windows, frames)
    window_controls = AtspiControlReader(frames, window)
    window_reader = X11WindowReader(server, windows, window)
    input_device = XTestInputDevice(server, clock)
    close_tab = shortcut_for(OperatingSystem.LINUX, ShortcutAction.CLOSE_TAB)
    launcher = TabbedBrowserLauncher(processes, window_controls, window_reader,
        InputActions(input_device, window_reader), last_tab_chord, close_tab.chord, window.activate, clock)
    return BrowserDriver(launcher, input_device, window_reader, window_controls, camera, launcher.describe_state,
        frozenset())
