# The result that a Mac hands over. The tests may have changed anything on the Mac, so it is read as untrusted text.
import json

from mark import Mark
from status import ERROR, FAILURE, PENDING, SUCCESS, Status

RESULT_FILE = "result.json"

# What a Mac hands over when a head ended the script that runs its tests.
SCRIPT_ENDED = "The script that runs the tests ended early"

STATES = {Mark.PASSED: SUCCESS, Mark.FAILED: FAILURE, Mark.INCOMPLETE: ERROR, Mark.LOST: PENDING}

# GitHub takes at most 140 characters as the description of a status.
MOST_CHARACTERS = 140


# The JSON text of a result, and whether the Mac takes no further head.
def write_result(mark: Mark, description: str, is_last: bool) -> str:
    return json.dumps({"mark": mark.value, "description": description, "is_last": is_last})


# The status with the address that the text of write_result asks for, and whether the Mac takes no further head. Text of
# any other form is no result.
def read_result(text: str, address: str) -> tuple[Status, bool]:
    try:
        fields = json.loads(text)
        mark = Mark(fields["mark"])
        state = STATES[mark]
        description = "".join(letter for letter in str(fields["description"]) if letter.isprintable())
    except (ValueError, RecursionError, KeyError, TypeError):
        return Status(PENDING, "", address, Mark.LOST), False

    return Status(state, description[:MOST_CHARACTERS], address, mark), fields.get("is_last") is True