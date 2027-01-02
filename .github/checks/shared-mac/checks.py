# What the shared Mac takes from the modules of the other checks, which lie in the folder above this one.
import sys
from pathlib import Path

CHECKS_FOLDER = Path(__file__).resolve().parents[1]
sys.path.append(str(CHECKS_FOLDER))

import check_part
import check_system
import report
import step_notes
import text_files

ENCODING = text_files.ENCODING
print_error = report.print_error
print_quietly = report.print_quietly
print_warning = report.print_warning

Part = check_part.Part
System = check_system.System

APP_STATE = step_notes.APP_STATE
BASE_APP = step_notes.BASE_APP
DOWNLOADS_END = step_notes.DOWNLOADS_END
STEP_OUTPUT = step_notes.STEP_OUTPUT
NOTES_FILE = step_notes.NOTES_FILE
SUMMARY_FILE = step_notes.SUMMARY_FILE
Note = step_notes.Note
noted_steps = step_notes.noted_steps
running_steps = step_notes.running_steps
