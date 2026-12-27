from pathlib import Path

from browsers.planted_files import PLANTED_CONTENTS, PLANTED_FILES


# Writes both made-up game files, which pass the test of the app, into the folder and returns their paths by their
# names.
def write_files(folder: str) -> dict[str, Path]:
    files = {name: Path(folder).resolve() / name for name in PLANTED_FILES.values()}

    for key, name in PLANTED_FILES.items():
        files[name].write_bytes(PLANTED_CONTENTS[key])

    return files
