# The files that the steps on a Mac hand to each other, and the limits of their work.
import os
from pathlib import Path

from github_hub import RESULT_FILE

FOLDER = Path.home() / "shared-mac"

# The state of the Mac before the first pull request, which is written once, at the start of the job.
NOTED = FOLDER / "noted"
STATE = NOTED / "state.json"

# The name of the last test of this Mac.
TESTED = NOTED / "tested.txt"

RESULT = FOLDER / RESULT_FILE

# The checkout and the temporary folder of the pull request in test.
CHECKOUT = FOLDER / "checkout"
TEMP = FOLDER / "temp"

# The minutes after which a Mac without a head ends. The coordinator starts on Linux, and of the 6,071 Linux jobs of
# 2026-12-22 and 23 96 % got their machine within 20 minutes.
WAIT_MINUTES = float(os.environ.get("WAIT_MINUTES", "20"))

# The minutes after which the test of one pull request ends as failed. The longest green one of 2026-12-22 and 23 took
# 16 minutes.
TEST_MINUTES = float(os.environ.get("TEST_MINUTES", "45"))

# The minutes after the start of the job after which no test starts, because GitHub ends the job after 360. The rest
# after a whole test is for the cleaning, the checkout and the uploads.
LAST_START_MINUTES = 340 - TEST_MINUTES