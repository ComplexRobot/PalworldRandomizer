import json
import re
from pathlib import Path

from desktop.kept_files import ENCODING
from driver.app_data import settings_path

# The names of the file in which the app keeps the settings of the randomizer, and of the one in which version 2.x kept
# them. Both lie in the folder of the other settings.
RANDOMIZER_FILE = "RandomizerSettings.json"
RELEASED_FILE = "AutoSavedTemplate.json"

# What stands after the name of a file in the name of its draft, which the app writes before it replaces the file.
DRAFT_ENDING = ".new"

# The files of the repo with the entries of all settings, and with texts of files of version 2.x. The first text is the
# whole file that version 2.16.6 wrote on Windows, with RELEASED_SEED as the number and with its switch on.
_REPO = Path(__file__).resolve().parents[4]
_SETTINGS = _REPO / "PalworldRandomizer.Core" / "Metadata" / "Settings.yaml"
_RELEASED_TEXTS = _REPO / "PalworldRandomizer.DomRenderer" / "UI" / "Randomizer" / "ReleasedTemplates.json"
RELEASED_SEED = 123456789

# The start of the entry of a setting with its name, and the line ending of the files that .NET writes on Windows.
_SETTING_NAME = re.compile(r"^-   name: (\w+)$", re.MULTILINE)
_LINE_ENDING = "\r\n"


# The file of the name in the folder with the settings of the app.
def config_path(name: str) -> Path:
    return settings_path().with_name(name)


# The names of all settings of the randomizer.
def setting_names() -> list[str]:
    return _SETTING_NAME.findall(_SETTINGS.read_text(ENCODING))


# The file that version 2.16.6 wrote.
def released_file() -> bytes:
    written, *_ = json.loads(_RELEASED_TEXTS.read_text(ENCODING))
    return _LINE_ENDING.join(written["Text"]).encode(ENCODING)


# What changes when the app puts another file in the place of the one at the path or writes to it, or None without a
# file. Reading the file itself again and again could keep Windows from replacing it.
def file_state(path: Path) -> tuple[int, int, int] | None:
    try:
        found = path.stat()
    except FileNotFoundError:
        return None

    return found.st_ino, found.st_mtime_ns, found.st_size
