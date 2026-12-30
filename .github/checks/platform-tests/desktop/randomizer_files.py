from pathlib import Path

from driver.app_data import settings_path

# What stands after the name of a file in the name of its draft, which the app writes before it replaces the file.
DRAFT_ENDING = ".new"


# The file of the name in the folder with the settings of the app.
def config_path(name: str) -> Path:
    return settings_path().with_name(name)


# What changes when the app puts another file in the place of the one at the path or writes to it, or None without a
# file. Reading the file itself again and again could keep Windows from replacing it.
def file_state(path: Path) -> tuple[int, int, int] | None:
    try:
        found = path.stat()
    except FileNotFoundError:
        return None

    return found.st_ino, found.st_mtime_ns, found.st_size
