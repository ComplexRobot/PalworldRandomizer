# What the shared Mac takes from the modules of the other checks, which lie in the folder above this one.
import sys
from pathlib import Path

CHECKS_FOLDER = Path(__file__).resolve().parents[1]
sys.path.append(str(CHECKS_FOLDER))

import report
import step_notes
import text_files

ENCODING = text_files.ENCODING
print_error = report.print_error
print_warning = report.print_warning

APP_STATE = step_notes.APP_STATE
BASE_APP = step_notes.BASE_APP
BROWSER_CHECKOUT = step_notes.BROWSER_CHECKOUT
NOTES_FILE = step_notes.NOTES_FILE
SCREENSHOTS_FOLDER = step_notes.SCREENSHOTS_FOLDER
Note = step_notes.Note
noted_steps = step_notes.noted_steps