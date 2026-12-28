import json
import sys
import tempfile
from collections.abc import Mapping
from pathlib import Path
from types import MappingProxyType

from driver.app_data import settings_path

# The folder of made_up_game_files.py and text_files.py lies above that of the platform tests. Each live test takes in
# this module and so finds those too.
sys.path.append(str(Path(__file__).resolve().parents[2]))

from made_up_game_files import ARCHIVE_FILE, ASSETS, FILES, MAPPINGS_FILE
from text_files import ENCODING

# The name of each game file in the settings of the app, with the name that the file has on the disk.
FILE_NAMES: Mapping[str, str] = MappingProxyType({"Archive": "Pal-Windows.pak", "Mappings": "Mappings.usmap"})

# The name of the version of the game in the settings of the app.
VERSION_NAME = "GameVersion"

# The folder of the files that the app finds at each start of a test.
FOLDER = Path(tempfile.gettempdir()).resolve() / "PalworldRandomizerGameFiles"

# The made-up file that takes the place of each game file, by the name in the settings. Both pass the test of the app,
# and the app loads its data from them.
MADE_UP_NAMES: Mapping[str, str] = MappingProxyType({"Archive": ARCHIVE_FILE, "Mappings": MAPPINGS_FILE})

# The table that ARCHIVE_WITHOUT_CAGES_FILE lacks, which the error of its loading names.
MISSING_TABLE = Path(ASSETS["CapturedCageTable"]).stem


# The paths of both game files in the folder, by their names in the settings.
def paths_in(folder: Path) -> dict[str, str]:
    return {name: str(folder / file_name) for name, file_name in FILE_NAMES.items()}


# Writes both made-up game files into the folder and lets the app start as after an earlier one in which the user chose
# them and nothing else, so that it opens the New Tab page and shows no message about them.
def keep_game_files(folder: Path = FOLDER) -> None:
    folder.mkdir(exist_ok=True)
    paths = paths_in(folder)

    for name, path in paths.items():
        Path(path).write_bytes(FILES[MADE_UP_NAMES[name]]())

    settings = settings_path()
    settings.parent.mkdir(parents=True, exist_ok=True)
    settings.write_text(json.dumps(paths), ENCODING)
