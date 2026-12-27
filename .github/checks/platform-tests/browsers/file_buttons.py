# The buttons of Setup that open the dialog for a game file, and the choice of a file with them.
from pathlib import Path

from browsers.file_dialog import FileDialog
from browsers.start_limits import STEP_SECONDS
from cases.locators import Locators
from driver.control import Control
from driver.session import Session

# How the name of the button starts that opens the first dialog for a file, before the name of the file.
CHOOSE = "Choose file"


# The one button of the page with the name, once it shows.
def find_button(session: Session, name: str) -> Control:
    return session.waits.wait_until(f"find {name!r}", "one button",
        lambda: Locators(session.read_controls()).button(name), lambda _: True, STEP_SECONDS)


# Clicks the button whose name starts so beside the box of the file, and chooses the file in the dialog.
def choose_file(session: Session, dialog: FileDialog, file: Path, button: str = CHOOSE) -> None:
    found = find_button(session, f"{button} {file.name}")
    dialog.choose(file, lambda: session.actions.click(found.bounds.center))
