from pathlib import Path

from browsers.planted_files import PLANTED_CONTENTS, PLANTED_FILES
from made_up_game_files import FILES


# Writes both made-up game files, which pass the test of the app, into the folder and returns their paths by their
# names.
def write_files(folder: str) -> dict[str, Path]:
    files = {name: Path(folder).resolve() / name for name in PLANTED_FILES.values()}

    for key, name in PLANTED_FILES.items():
        files[name].write_bytes(PLANTED_CONTENTS[key])

    return files


# Writes the made-up file into a new folder in the given one, under the name of the game file that it takes the place
# of, and returns its path.
def write_other_file(folder: str, made_up_name: str, name: str) -> Path:
    file = Path(folder).resolve() / Path(made_up_name).stem / name
    file.parent.mkdir()
    file.write_bytes(FILES[made_up_name]())
    return file
