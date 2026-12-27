from collections.abc import Iterator

from driver.control import Control

# The name of the button that closes a message.
CLOSE_MESSAGE = "Close notification"

# The name of the section about the game files on Setup.
GAME_FILES_SECTION = "Game files"

# What the section says while .NET is still to come, once it did not start or ended, and once the data of a game of the
# version is loaded.
WAITING = "Waiting for .NET, which tests the files."
STOPPED = "The files cannot be tested, because .NET does not run. Close the app and open it again."
READY = "Both files passed the test, and the game data is loaded. The game has the version {0}."


# The names of the controls in the section about the game files, among which is what the section says. None while the
# window does not show Setup.
def setup_texts(root: Control) -> list[str]:
    return [control.name for control in _section_controls(root)]


# The names of the controls outside of that section, among which are the texts of the messages.
def other_texts(root: Control) -> list[str]:
    in_section = {id(control) for control in _section_controls(root)}
    return [control.name for control in root.walk() if id(control) not in in_section]


# Whether each text stands in one of the names.
def holds_each(names: list[str], texts: tuple[str, ...]) -> bool:
    return all(any(text in name for name in names) for text in texts)


# The controls in the section.
def _section_controls(root: Control) -> Iterator[Control]:
    return (held for control in root.walk() if control.name == GAME_FILES_SECTION for held in control.walk())
