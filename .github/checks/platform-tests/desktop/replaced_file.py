import sys
from pathlib import Path

from desktop.kept_files import ENCODING
from driver.systems import WINDOWS
from driver.transient_error import TransientError


# The text of a file that the app replaces while it runs. On Windows, the app holds the file for a moment after that,
# and Python's own way to read shares the file too little. The system then refuses the read, or refuses to let the app
# replace the file during it. So the read shares the file with every use. A read that the system refuses all the same,
# or that finds no file while the app replaces it, raises a TransientError, so that a wait reads again.
def read_replaced_file(path: Path) -> str:
    opener = None

    if sys.platform == WINDOWS:
        from windows.win32 import open_shared

        opener = open_shared

    try:
        with open(path, encoding=ENCODING, opener=opener) as file:
            return file.read()
    except (PermissionError, FileNotFoundError) as error:
        raise TransientError(f"{path} could not be read: {error}") from error
