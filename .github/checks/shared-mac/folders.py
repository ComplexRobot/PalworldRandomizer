# The files and folders that the steps on a Mac hand to each other.
from pathlib import Path

from result import RESULT_FILE

FOLDER = Path.home() / "shared-mac"

# The state of the Mac before the first pull request, which is written once, at the start of the job.
NOTED = FOLDER / "noted"
STATE = NOTED / "state.json"

# The name of the last test of this Mac.
LAST_TEST = NOTED / "tested.txt"

RESULT = FOLDER / RESULT_FILE

# The checkout and the temporary folder of the pull request in test.
CHECKOUT = FOLDER / "checkout"
TEMP = FOLDER / "temp"

# The archives of the compiled crates that one pull request leaves to the next one.
CRATES = FOLDER / "crates"

# The downloaded crates of Cargo, which every pull request leaves to the next one.
REGISTRY = Path.home() / ".cargo/registry"
