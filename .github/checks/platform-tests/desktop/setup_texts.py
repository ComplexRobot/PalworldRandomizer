from collections.abc import Iterator

from driver.control import Control

# The name of the section about the game files on Setup, and that of its button that tests the files again.
GAME_FILES_SECTION = "Game files"
TEST_AGAIN = "Test again"

# What the section says while .NET is still to come, once it did not start or ended, during a loading, and once the data
# of a game of the version is loaded.
WAITING = "Waiting for .NET, which tests the files."
STOPPED = "The files cannot be tested, because .NET does not run."
LOADING = "Both files passed the test. Loading the game data."
READY = "Both files passed the test, and the game data is loaded. The game has the version {0}."

# The title of the message about a file that the user did not choose, and of the one about files that passed.
EMPTY_TITLE = "{0} is missing"
PASSED_TITLE = "The game files work"

# The title of the message about an outdated mapping file and of the one about a loading that failed, each with the text
# that both the message and the section say.
OLD_MAPPINGS_TITLE = "Mappings.usmap looks out of date"
OLD_MAPPINGS = "Mappings.usmap does not fit the game. Get a newer one, or repair the game if that does not help."
LOADING_FAILED_TITLE = "The game data could not be loaded"
LOADING_FAILED = "Both files passed, but the loading failed. Choose Test again on Setup or get a newer Mappings.usmap."

# The title and the text of the message about a new version of the game, and what the text adds while the files have not
# passed.
VERSION_TITLE = "The game has a new version"
VERSION_TEXT = "The game now has the version {0}."
MAPPINGS_ADVICE = " A new version can need a new Mappings.usmap."


# The names of the controls in the section about the game files, among which is what the section says. None while the
# window does not show Setup.
def setup_texts(root: Control) -> list[str]:
    return [control.name for control in section_controls(root, GAME_FILES_SECTION)]


# The names of the controls outside of that section, among which are the texts of the messages.
def other_texts(root: Control) -> list[str]:
    in_section = {id(control) for control in section_controls(root, GAME_FILES_SECTION)}
    return [control.name for control in root.walk() if id(control) not in in_section]


# Whether each text stands in one of the names.
def holds_each(names: list[str], texts: tuple[str, ...]) -> bool:
    return all(any(text in name for name in names) for text in texts)


# The controls in the section of the name on Setup, none while the section does not show.
def section_controls(root: Control, section: str) -> Iterator[Control]:
    return (held for control in root.walk() if control.name == section for held in control.walk())
