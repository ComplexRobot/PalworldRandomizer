# What system_checks.py and the shared Mac, which runs it, must both know: the notes on the steps, and the paths and the
# variable that one side writes and the other reads.
import enum
from pathlib import Path

from text_files import ENCODING

# The files and the folder in RUNNER_TEMP that hold the notes and the screenshots of the failed cases in Safari.
NOTES_FILE = "system-checks.txt"
SCREENSHOTS_FOLDER = "case-screenshots"

# The folder in the checkout with the app that the start is compared with.
BASE_APP = ".build/base-app"

# The folder in the checkout with the state of the desktop app at the first failed test, and with that app.
APP_STATE = ".build/app-state"

# The variable with the folder of the checkout that holds the browser publication and the cases for it in Safari.
BROWSER_CHECKOUT = "BROWSER_CHECKOUT"


# What happened to a step: it started, and then it passed, failed or could not download what the later ones need.
class Note(enum.Enum):
    STARTED = "started"
    PASSED = "passed"
    FAILED = "failed"
    UNAVAILABLE = "unavailable"


# Writes the note on the step with the name to the open file.
def write_note(file, note, name):
    print(f"{note.value}\t{name}", file=file, flush=True)


# The names of the steps on which the file at the path, if it exists, holds the note.
def noted_steps(path, note):
    lines = Path(path).read_text(encoding=ENCODING).splitlines() if Path(path).exists() else []
    return [name for word, name in (line.split("\t") for line in lines) if word == note.value]