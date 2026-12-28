from enum import StrEnum


# What .NET found out about a game file, by the names that GameFileState.cs gives.
class GameFileState(StrEnum):
    PASSED = "Passed"
    UNREADABLE = "Unreadable"
    OUT_OF_DATE = "OutOfDate"
    NOT_TESTED = "NotTested"
    UNOPENED = "Unopened"


# The text by which an entry of the error log tells that .NET refused the game files in these states.
def refusal_of(archive: str, mappings: str) -> str:
    return f"The archive is {archive} and the mapping file is {mappings}."
