import json
import tempfile
from pathlib import Path

from driver.app_data import settings_path

# The name of each game file in the settings of the app, with the name that the file has on the disk.
FILE_NAMES = {"Archive": "Pal-Windows.pak", "Mappings": "Mappings.usmap"}

# The folder of the files that the app finds at each start of a test.
FOLDER = Path(tempfile.gettempdir()).resolve() / "PalworldRandomizerGameFiles"

# What the files hold, since nothing reads them yet.
CONTENT = "A game file of the tests."
ENCODING = "utf-8"


# Writes both game files into the folder and lets the app start as after an earlier one in which the user chose them and
# nothing else, so that it opens the New Tab page.
def keep_game_files(folder: Path = FOLDER) -> None:
    folder.mkdir(exist_ok=True)
    paths = {name: str(folder / file_name) for name, file_name in FILE_NAMES.items()}

    for path in paths.values():
        Path(path).write_text(CONTENT, ENCODING)

    settings = settings_path()
    settings.parent.mkdir(parents=True, exist_ok=True)
    settings.write_text(json.dumps(paths), ENCODING)
