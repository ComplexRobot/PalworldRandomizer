# Usage: python3 -B clean_mac.py, in a job with a Mac before each pull request, with psutil on the PYTHONPATH.
# Before the first one it writes down the state of the computer: the processes, the entries of the folders in which apps
# keep their data, and copies of the settings, the permissions and the installed .NET. Before each further one it brings
# the computer back to that state: it ends each process and removes each file that came since, and restores what
# changed. It keeps the tools and packages of KEPT. Prints what it does, and exits 1 when something stays, which ends
# the job, so that no pull request is tested on a computer that another one changed.
import json
import sys
import tempfile
from pathlib import Path

import files
import mac_settings
import processes
from context import FOLDER, NOTED, STATE, TESTED

HOME = Path.home()
LIBRARY = HOME / "Library"
TEMPORARY = Path(tempfile.gettempdir()).resolve()

# The folders of the user that are copied and restored, beside the files that lie in the user's folder itself.
RESTORED = ("Library/Preferences", "Library/LaunchAgents", "Library/Safari", "Library/Containers/com.apple.Safari",
    ".dotnet", ".config")

# The entries that may come during a test and stay.
KEPT = {HOME / ".cargo", HOME / ".cargo/registry", HOME / ".cargo/git", HOME / ".nuget", HOME / ".npm",
    LIBRARY / "Caches/pip"}


# The folders of which each new entry is removed. TEMPORARY has a folder for caches beside it.
def watched() -> list[Path]:
    inside = [path for path in LIBRARY.iterdir() if path.is_dir()] if LIBRARY.is_dir() else []
    return [HOME, FOLDER, HOME / ".cargo", HOME / ".local/share", LIBRARY, *inside, TEMPORARY, TEMPORARY.parent / "C",
        Path("/private/tmp"), Path("/Applications"), Path("/Library/LaunchAgents")]


# Writes down the state of the computer.
def note() -> None:
    NOTED.mkdir(parents=True)
    TESTED.touch()
    copied = [name for name in RESTORED if (HOME / name).exists()]
    copied += [path.name for path in HOME.iterdir() if path.is_file() and not path.is_symlink()]

    for name in copied:
        files.copy(HOME / name, NOTED / "home" / name)

    if sys.platform == files.MACOS:
        mac_settings.note(NOTED / "settings")

    STATE.write_text(json.dumps({"copied": copied, "entries": files.entries(watched()),
        "processes": [processes.key(process) for process in processes.running()]}), encoding="utf-8")


# Brings the computer back to the noted state, and returns what stays.
def clean() -> list[object]:
    noted = json.loads(STATE.read_text(encoding="utf-8"))
    left: list[object] = list(processes.end_new(set(noted["processes"])))
    left += files.remove_new(noted["entries"], KEPT)

    for name in noted["copied"]:
        left += files.restore(HOME / name, NOTED / "home" / name)

    if sys.platform == files.MACOS:
        left += mac_settings.restore(NOTED / "settings")

        if not mac_settings.restart_programs():
            left.append("a Dock that did not start again")

    return left


if __name__ == "__main__":
    if not NOTED.exists():
        note()
        sys.exit()

    remaining = clean()

    for item in remaining:
        print(f"::error::The cleaning after a pull request left {item}")

    sys.exit(1 if remaining else 0)