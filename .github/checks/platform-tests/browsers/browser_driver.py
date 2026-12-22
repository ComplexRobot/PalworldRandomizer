from collections.abc import Callable
from dataclasses import dataclass

from browsers.browser_launcher import BrowserLauncher
from cases.shortcut import Chord
from driver.control_reader import ControlReader
from driver.input_device import InputDevice
from driver.screen_camera import ScreenCamera
from driver.window_reader import WindowReader


# What a system supplies to run the cases in one browser, all of it about the browser's one window.
@dataclass(frozen=True)
class BrowserDriver:
    launcher: BrowserLauncher
    input_device: InputDevice
    window_reader: WindowReader
    # Reads the whole browser window. It reports the page as a control with the role DOCUMENT below the window.
    window_controls: ControlReader
    # Takes the pictures of the screen for the evidence of failed cases.
    camera: ScreenCamera
    # The browser's own state in words, such as "2 browser tabs, 1 closed".
    describe_state: Callable[[], str]
    # The chords that the browser keeps with nothing to show in the state the launcher starts it in, such as Command+9
    # in Safari, which selects the last tab, the app's own. Every other chord that the browser keeps must take the focus
    # from the page.
    unseen_chords: frozenset[Chord]
