# The files of this user outside the checkout: which entries the watched folders hold, and copies of the settings.
import contextlib
import os
import shutil
import subprocess
import sys
from pathlib import Path

MACOS = "darwin"

# macOS keeps files of its own under names that start so, some of which nobody else may remove.
SYSTEM_NAME = "com.apple."


# The size and the time of the last change of each file in the folder, by its path in it.
def state(folder: Path) -> dict[str, tuple[int, int]]:
    found = {}

    for parent, _, names in os.walk(folder):
        for name in names:
            path = Path(parent, name)

            # macOS replaces some of its files at any time.
            with contextlib.suppress(FileNotFoundError):
                status = path.lstat()
                found[str(path.relative_to(folder))] = (status.st_size, status.st_mtime_ns)

    return found


# The names of the entries of each folder that exists and that macOS lets this user read.
def entries(folders: list[Path]) -> dict[str, list[str]]:
    return {str(folder): sorted(os.listdir(folder)) for folder in folders if os.access(folder, os.R_OK)
        and _is_listed(folder)}


# Whether the folder can be listed. macOS refuses that for some folders although their mode allows it.
def _is_listed(folder: Path) -> bool:
    try:
        os.listdir(folder)
        return True
    except (PermissionError, NotADirectoryError):
        return False


# Removes each entry that is not among the known ones of its folder and has no path among the kept, and prints it.
# Returns those that are still there, without the ones of macOS.
def remove_new(known: dict[str, list[str]], kept: set[Path]) -> list[Path]:
    left = []

    for folder, names in known.items():
        if not Path(folder).is_dir():
            continue

        for path in (Path(folder, name) for name in sorted(set(os.listdir(folder)) - set(names))):
            if path in kept:
                continue

            print(f"Removing {path}", flush=True)
            subprocess.run(["sudo", "rm", "-rf", str(path)], stderr=subprocess.DEVNULL)

            if os.path.lexists(path) and not path.name.startswith(SYSTEM_NAME):
                left.append(path)

    return left


# Copies the file or folder to the place with the times of its files. On macOS the copy shares the storage until one of
# the two changes.
def copy(source: Path, place: Path) -> None:
    place.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["cp", "-cRp" if sys.platform == MACOS else "-Rp", str(source), str(place)])


# Gives each file of the folder the content that the copy has, removes the files that the copy lacks, and prints each.
# Returns those that still differ, without the ones of macOS.
def restore(folder: Path, original: Path) -> list[Path]:
    wanted = state(original)
    found = state(folder) if folder.exists() else {}

    for name in sorted(set(wanted) | set(found)):
        if wanted.get(name) != found.get(name):
            print(f"Restoring {folder / name}", flush=True)

            try:
                (folder / name).unlink(missing_ok=True)

                if name in wanted:
                    copy(original / name, folder / name)
            except OSError as refusal:
                print(f"It could not be restored: {refusal}", flush=True)

    after = state(folder) if folder.exists() else {}
    return [folder / name for name in sorted(set(wanted) | set(after))
        if wanted.get(name) != after.get(name) and not Path(name).name.startswith(SYSTEM_NAME)]


# Removes the folder with all that it holds.
def remove(folder: Path) -> None:
    if folder.exists():
        shutil.rmtree(folder, ignore_errors=True)
        subprocess.run(["sudo", "rm", "-rf", str(folder)], check=True)
