# The result that a Mac hands over. The tests may have changed anything on the Mac, so it is read as untrusted text.
import json

from entry import Entry
from kind import Kind

ACCEPTED = (Kind.PASSED.value, Kind.FAILED.value, Kind.INCOMPLETE.value, Kind.FAULT.value)

# GitHub takes at most 140 characters as the description of a status.
MOST_CHARACTERS = 140


# The entry with the kind and the description in the JSON text and the address of the log. Text of any other form is a
# fault.
def read_result(text: str, url: str) -> Entry:
    try:
        fields = json.loads(text)
    except (ValueError, RecursionError):
        fields = None

    if not isinstance(fields, dict) or fields.get("kind") not in ACCEPTED:
        fields = {"kind": Kind.FAULT.value, "description": "The Mac handed over no readable result"}

    description = "".join(letter for letter in str(fields.get("description")) if letter.isprintable())
    return Entry(Kind(fields["kind"]), 0, 0, 0, description[:MOST_CHARACTERS], url)