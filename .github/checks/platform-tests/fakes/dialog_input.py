# What the contract tests of the file dialogs choose, the input and the command that this takes, and the box of a dialog
# of Windows.
from pathlib import Path

from driver.rectangle import Rectangle

FILE = Path("Pal-Windows.pak")

# The input that has a dialog take the text of its box, and the input that pastes a text.
ENTER = ["press Enter", "release Enter"]
PASTE = ["press Control", "press v", "release v", "release Control"]

# The command with which PowerShell copies the path of the file.
COPY_COMMAND = f"Set-Clipboard -Value '{FILE}'"

# The place of the box for the name of the file in a dialog of Windows.
BOX_AREA = Rectangle(0, 0, 200, 24)
