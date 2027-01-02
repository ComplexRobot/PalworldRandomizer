# The files of this user: which entries the watched folders hold, and copies of the settings.
import contextlib
import ctypes
import filecmp
import os
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path

MAC = "darwin"

# macOS keeps files of its own under names that start so, some of which nobody else may remove.
SYSTEM_NAME = "com.apple."


# The names of the entries of each folder that exists and that macOS lets this user read.
def entries(folders: list[Path]) -> dict[str, list[str]]:
    listed = {}

    for folder in folders:
        with contextlib.suppress(OSError):
            listed[str(folder)] = os.listdir(folder)

    return listed


# Removes the file or folder at the path, also one of root. Prints its errors, unless these go to another place.
def remove(path: Path, errors: int | None = None) -> None:
    subprocess.run(["sudo", "rm", "-rf", str(path)], stderr=errors)


# Removes each entry that is not among the known ones of its folder and has no path among the kept, and prints it.
# Returns those that are still there, without the ones of macOS.
def remove_new(known: dict[str, list[str]], kept: set[Path]) -> list[Path]:
    new = [Path(folder, name) for folder, names in entries([Path(folder) for folder in known]).items()
        for name in sorted(set(names) - set(known[folder])) if Path(folder, name) not in kept]

    for path in new:
        print(f"Removing {path}", flush=True)
        remove(path, subprocess.DEVNULL)

    return [path for path in new if os.path.lexists(path) and not path.name.startswith(SYSTEM_NAME)]


# Copies the file or folder to the place with the times of its files. On macOS the copy shares the storage until one of
# the two changes. Returns whether the place got all of it, which macOS refuses for some of its folders.
def copy(source: Path, place: Path) -> bool:
    place.parent.mkdir(parents=True, exist_ok=True)

    if sys.platform == MAC and clone(source, place):
        return True

    return subprocess.run(["cp", "-cRp" if sys.platform == MAC else "-Rp", str(source), str(place)]).returncode == 0


# Has macOS clone the file or folder to the place in one call, which for a folder takes a fraction of the time that a
# copy of each of its files takes. Returns whether it did, and leaves nothing at the place otherwise.
def clone(source: Path, place: Path) -> bool:
    is_cloned = ctypes.CDLL(None).clonefile(os.fsencode(source), os.fsencode(place), 0) == 0

    if not is_cloned and os.path.lexists(place):
        remove(place)

    return is_cloned


# Puts a new copy of the original in the place of the folder, whatever that holds. Returns the folder when a part of the
# old one stayed or a part of the new one is missing.
def replace(folder: Path, original: Path) -> list[Path]:
    print(f"Replacing {folder}", flush=True)
    remove(folder)
    return [] if not os.path.lexists(folder) and copy(original, folder) else [folder]


# Gives the file or folder what its copy holds, and prints each path that differs. Returns those that still do, without
# the ones of macOS.
def restore(path: Path, original: Path) -> list[Path]:
    for changed in differences(path, original):
        print(f"Restoring {changed}", flush=True)

    end = "/" if original.is_dir() else ""
    subprocess.run(["rsync", "-a", "--delete", f"{original}{end}", f"{path}{end}"])
    return [changed for changed in differences(path, original) if not changed.name.startswith(SYSTEM_NAME)]


# The paths in the folder, or the path of the file itself, that hold something else than the copy.
def differences(path: Path, original: Path) -> Iterator[Path]:
    if not path.exists() or original.is_file():
        if not path.is_file() or not filecmp.cmp(path, original, shallow=False):
            yield path

        return

    # macOS refuses to list some of its folders.
    with contextlib.suppress(PermissionError):
        compared = filecmp.dircmp(path, original, ignore=[], hide=[])
        names = (*compared.left_only, *compared.right_only, *compared.common_funny, *compared.diff_files,
            *compared.funny_files)
        yield from (path / name for name in names if not are_same_links(path / name, original / name))

        for name in compared.common_dirs:
            if not are_same_links(path / name, original / name):
                yield from differences(path / name, original / name)


# Whether both are links with the same target, which can lead elsewhere from the folder of the copy.
def are_same_links(path: Path, original: Path) -> bool:
    return path.is_symlink() and original.is_symlink() and path.readlink() == original.readlink()