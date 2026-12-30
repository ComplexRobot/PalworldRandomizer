# What the section says while .NET is still to come, once it did not start or ended, during a loading, and once the data
# of a game of the version is loaded.
WAITING = "Waiting for .NET, which tests the files."
STOPPED = "The files cannot be tested, because .NET does not run."
LOADING = "Both files passed the test. Loading the game data."
READY = "Both files passed the test, and the game data is loaded. The game has the version {0}."

# The title of the message about a file that the user did not choose, and what the message and the warning beside its
# box say.
EMPTY_TITLE = "{0} is missing"
EMPTY_TEXT = "The app needs {0} to read the game data. Choose the file in its box on Setup."

# What Setup says about a file that the system does not let the app read.
UNOPENED = "The app is not allowed to read {0}, or another program blocks it. Close the game, or choose a copy."


# The title of the message about files that passed, and of the one about files that did not.
PASSED_TITLE = "The game files work"
REFUSED_TITLE = "The game files did not pass the test"

# What the message and the section say first about a damaged file of each kind, and what they say about one that works.
ARCHIVE_DAMAGED = "{0} is damaged or not the game's archive."
MAPPINGS_DAMAGED = "{0} is damaged or no mapping file."
WORKS = "{0} works."

# The title of the message about a .NET that ended while the app runs.
ENDED_TITLE = "The app cannot work on the game files"

# The title of the message about an outdated mapping file and of the one about a loading that failed, each with the text
# that both the message and the section say, and the whole message about the mapping file.
OLD_MAPPINGS_TITLE = "Mappings.usmap looks out of date"
OLD_MAPPINGS = "Mappings.usmap does not fit the game. Get a newer one, or repair the game if that does not help."
OLD_MAPPINGS_TOAST = [OLD_MAPPINGS_TITLE, OLD_MAPPINGS]
LOADING_FAILED_TITLE = "The game data could not be loaded"
LOADING_FAILED = "Both files passed, but the loading failed. Choose Test again on Setup or get a newer Mappings.usmap."

# The title and the text of the message about a new version of the game, and what the text adds while the files have not
# passed.
VERSION_TITLE = "The game has a new version"
VERSION_TEXT = "The game now has the version {0}."
MAPPINGS_ADVICE = " A new version can need a new Mappings.usmap."
