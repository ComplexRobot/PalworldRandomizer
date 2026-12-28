from collections.abc import Callable
from dataclasses import dataclass

from browsers.browser_launcher import BrowserLauncher
from browsers.file_dialog import FileDialog
from browsers.file_filter import FileFilter
from browsers.keyed_file_filter import KeyedFileFilter
from cases.shortcut import Chord
from driver.app_window_reader import AppWindowReader
from driver.clock import Clock
from driver.control_reader import ControlReader
from driver.input_device import InputDevice
from driver.key import Key
from driver.rectangle import Rectangle
from driver.screen_camera import ScreenCamera

# The title of the toast with which the app tells that the browser does not let .NET run.
BLOCKED_TITLE = "The browser blocks a part of the app"


# What a system supplies to run the cases in one browser, all of it about the browser's one window.
@dataclass(frozen=True)
class BrowserDriver:
    launcher: BrowserLauncher
    input_device: InputDevice
    window_reader: AppWindowReader
    # Reads the whole browser window. It reports the page as a control with the role DOCUMENT below the window.
    window_controls: ControlReader
    # Takes the pictures of the screen for the evidence of failed cases.
    camera: ScreenCamera
    # The browser's own state in words, such as "2 browser tabs".
    describe_state: Callable[[], str]
    # The chords that the browser keeps with nothing to show in the state the launcher starts it in, such as Command+9
    # in Safari, which selects the last tab, the app's own. Every other chord that the browser keeps must take the focus
    # from the page.
    unseen_chords: frozenset[Chord]
    # Asks the system to give the window the bounds. The browser can keep a larger least size.
    place_window: Callable[[Rectangle], None]
    # The keys that load the page again without its service worker, by default those of Chrome and Firefox.
    hard_reload: Chord = (Key.CONTROL, Key.SHIFT, "r")
    # The title of the toast that the app shows when the browser blocks the storage of every site. Chrome and Firefox
    # then refuse service workers too, without which .NET does not run.
    blocked_storage_title: str = BLOCKED_TITLE
    # Tells whether the screen sleeps, or None when the driver does not know it.
    describe_screen: Callable[[], str] | None = None
    # Makes the dialog in which the user of the browser chooses a file, from the parts that FileDialog takes.
    file_dialog: Callable[..., FileDialog] = FileDialog
    # Makes what tells which files that dialog offers.
    file_filter: Callable[[FileDialog, Clock], FileFilter] = KeyedFileFilter
