# The states of a game file after the test by .NET.
from enum import StrEnum


# The states that the browser checks expect, by the names that GameFileState.cs gives them.
class GameFileState(StrEnum):
    PASSED = "Passed"
    UNREADABLE = "Unreadable"
    OUT_OF_DATE = "OutOfDate"
    NOT_TESTED = "NotTested"
    UNOPENED = "Unopened"
