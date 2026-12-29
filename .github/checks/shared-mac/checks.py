# What the shared Mac takes from the modules of the other checks, which lie in the folder above this one.
import sys
from pathlib import Path

CHECKS_FOLDER = Path(__file__).resolve().parents[1]
sys.path.append(str(CHECKS_FOLDER))

import report
import step_notes
import test_groups
import text_files

ENCODING = text_files.ENCODING
print_error = report.print_error
print_warning = report.print_warning

APP_STATE = step_notes.APP_STATE
BASE_APP = step_notes.BASE_APP
NOTES_FILE = step_notes.NOTES_FILE
Note = step_notes.Note
noted_steps = step_notes.noted_steps

# The file that says which groups of tests use a file, and the group with the tests on macOS.
TEST_GROUPS = test_groups.DATA
GROUP = test_groups.MAC
needed_groups = test_groups.needed_groups
files_and_patterns = test_groups.files_and_patterns
explanation = test_groups.explanation