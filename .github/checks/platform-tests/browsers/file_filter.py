from abc import ABC, abstractmethod
from collections.abc import Callable

from browsers.planted_files import PLANTED_FILES
from cases.locators import Locators
from driver.clock import Clock
from driver.limits import DIALOG_SECONDS
from driver.session import Session
from driver.synchronizer import wait_until

ARCHIVE, MAPPINGS = PLANTED_FILES.values()

# A file with the ending of no game file, which no program of the system knows.
OTHER_FILE = "Other.unknown"

# The files of the folder that tell whether the dialog has a filter, in the order in which it lists them.
FILTERED_FILES = (MAPPINGS, OTHER_FILE, ARCHIVE)

# An archive in the same folder, which the user chose before, so that the dialog opens in the folder. A dialog lists it
# before FILTERED_FILES.
FIRST_FILE = "First.pak"


# How a test sees which files the dialog of a browser offers for the archive, in a folder with FIRST_FILE and
# FILTERED_FILES.
class FileFilter(ABC):
    # Learns with is_open whether a dialog is open, closes it with cancel and waits on the clock.
    def __init__(self, is_open: Callable[[], bool], cancel: Callable[[], None], clock: Clock) -> None:
        self._is_open = is_open
        self._cancel = cancel
        self._clock = clock

    # Has the function open the dialog and requires it to offer ARCHIVE and no other of FILTERED_FILES. Where the dialog
    # has a switch to all files, requires it to offer the others too after that. Returns in words what it offers.
    @abstractmethod
    def check(self, session: Session, open_dialog: Callable[[], None]) -> str:
        pass

    # Closes the dialog without a file, if one is open.
    def close(self) -> None:
        if self._is_open():
            self._cancel()
            wait_until(self._clock, "close the file dialog", "no open dialog", self._is_open,
                lambda is_open: not is_open, DIALOG_SECONDS)


# Waits until the box of the archive on Setup holds the name of the file, for at most DIALOG_SECONDS.
def wait_for_choice(session: Session, step: str, name: str) -> None:
    session.waits.wait_until(step, f"{name!r} in the box of {ARCHIVE}",
        lambda: Locators(session.read_controls()).text_box(ARCHIVE).value, lambda value: value == name, DIALOG_SECONDS)
