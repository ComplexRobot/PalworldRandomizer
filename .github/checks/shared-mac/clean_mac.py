# Usage: python3 -B clean_mac.py <note or clean>, in a job with a Mac.
# note writes down the start of the job and the state of the computer before the first test: the processes, the entries
# of the folders in which apps keep their data, and copies of the settings, the permissions and the installed .NET.
# clean brings the computer back to that state after a test: it ends each process and removes each file that came since,
# and restores what changed. It keeps the tools, crates and packages of KEPT. Prints what it does, and exits 1 when
# something stays, which ends the job, so that no pull request is tested on a computer that another one changed.
import json
import shutil
import sys
import tempfile
from pathlib import Path

import context
import crates
import files
import mac_settings
import processes

NOTED = context.FOLDER / "noted"
STATE = NOTED / "state.json"
HOME = Path.home()
LIBRARY = HOME / "Library"
TEMPORARY = Path(tempfile.gettempdir()).resolve()

# The folders whose files are copied and restored.
RESTORED = (LIBRARY / "Preferences", LIBRARY / "LaunchAgents", HOME / ".dotnet", HOME / ".config")

# The entries that may come during a test and stay.
KEPT = {HOME / ".cargo", HOME / ".cargo/registry", HOME / ".cargo/git", HOME / ".nuget", HOME / ".npm",
    LIBRARY / "Caches/pip"}

# The step of system_checks.py after which every crate is compiled.
COMPILED = "passed\tRust lint"


# The folders of which each new entry is removed. TEMPORARY has a folder for caches beside it.
def watched() -> list[Path]:
    inside = [path for path in LIBRARY.iterdir() if path.is_dir()] if LIBRARY.is_dir() else []
    return [HOME, HOME / ".cargo", HOME / ".local/share", LIBRARY, *inside, TEMPORARY, TEMPORARY.parent / "C",
        Path("/private/tmp"), Path("/Applications"), Path("/Library/LaunchAgents")]


# The files that lie in the folder of the user itself, such as the settings of Git and of the shells.
def home_files() -> list[Path]:
    return [path for path in HOME.iterdir() if path.is_file() and not path.is_symlink()]


# Writes down the state of the computer.
def note() -> None:
    context.note_start()
    NOTED.mkdir()

    for folder in RESTORED:
        if folder.exists():
            files.copy(folder, NOTED / "folders" / folder.relative_to(HOME))

    for path in home_files():
        files.copy(path, NOTED / "home" / path.name)

    if sys.platform == files.MACOS:
        mac_settings.note(NOTED / "settings")

    STATE.write_text(json.dumps({"entries": files.entries(watched()),
        "processes": [process.key for process in processes.running()]}), encoding="utf-8")


# Restores the files of the user's folder that changed, and returns those that still differ.
def restore_home_files() -> list[Path]:
    copies = list((NOTED / "home").iterdir()) if (NOTED / "home").exists() else []
    changed = [path for path in copies
        if not (HOME / path.name).is_file() or (HOME / path.name).read_bytes() != path.read_bytes()]

    for path in changed:
        print(f"Restoring {HOME / path.name}", flush=True)
        shutil.copy2(path, HOME / path.name)

    return [HOME / path.name for path in changed if (HOME / path.name).read_bytes() != path.read_bytes()]


# Brings the computer back to the noted state, and returns what stays.
def clean() -> list[object]:
    noted = json.loads(STATE.read_text(encoding="utf-8"))
    left: list[object] = list(processes.end_new(set(noted["processes"])))
    steps = context.TEMP / "system-checks.txt"

    if steps.exists() and COMPILED in steps.read_text(encoding="utf-8").splitlines():
        crates.keep(context.CHECKOUT, context.CRATES)

    files.remove(context.CHECKOUT)
    files.remove(context.TEMP)
    left += files.remove_new(noted["entries"], KEPT)

    for folder in RESTORED:
        if (NOTED / "folders" / folder.relative_to(HOME)).exists():
            left += files.restore(folder, NOTED / "folders" / folder.relative_to(HOME))

    left += restore_home_files()

    if sys.platform == files.MACOS:
        left += mac_settings.restore(NOTED / "settings")

        if not mac_settings.restart_programs():
            left.append("a Dock that did not start again")

    return left


if __name__ == "__main__":
    if sys.argv[1] == "note":
        note()
    else:
        remaining = clean()

        for item in remaining:
            print(f"::error::The cleaning after a pull request left {item}")

        sys.exit(1 if remaining else 0)
