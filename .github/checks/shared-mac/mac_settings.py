# The settings of macOS that lie outside the folder of the user: the permissions of the apps and what they may do on the
# local network. And the programs of macOS that hold settings in memory.
import subprocess
import time
from pathlib import Path

from checks import print_warning
from processes import key, running

DOCK = "/System/Library/CoreServices/Dock.app/Contents/MacOS/Dock"
DOCK_SECONDS = 30
SETTLE_SECONDS = 3

# Each file with the program that reads it, which macOS starts again when it ends.
PERMISSIONS = (Path.home() / "Library/Application Support/com.apple.TCC/TCC.db",
    Path("/Library/Application Support/com.apple.TCC/TCC.db"))
LOCAL_NETWORK = Path("/Library/Preferences/com.apple.networkextension.plist")
READERS = {**{path: "tccd" for path in PERMISSIONS}, LOCAL_NETWORK: "nehelper"}
GRANTS = "select service, client, client_type, auth_value from access order by 1, 2, 3"


# The place of the file's copy in the folder.
def _place(folder: Path, path: Path) -> Path:
    return folder / str(path).strip("/").replace("/", "_")


# What the file holds: the grants of a database of permissions, and the bytes of any other file. Empty when it cannot be
# read.
def _content(path: Path) -> bytes:
    command = ["sqlite3", str(path), GRANTS] if path.suffix == ".db" else ["cat", str(path)]
    return subprocess.run(["sudo", *command], stdout=subprocess.PIPE).stdout


# Copies the files into the folder. Warns about each that cannot be read, because no change of it would show.
def note(folder: Path) -> None:
    folder.mkdir(parents=True)

    for path in READERS:
        subprocess.run(["sudo", "cp", "-p", str(path), str(_place(folder, path))])

        if not _content(path):
            print_warning(f"{path} cannot be read or is empty, so a change of it stays.")


# Restores each file that holds something else than its copy and ends its reader. Returns those that still differ.
def restore(folder: Path) -> list[Path]:
    changed = [path for path in READERS if _place(folder, path).exists()
        and _content(path) != _content(_place(folder, path))]

    for path in changed:
        print(f"Restoring {path}", flush=True)
        subprocess.run(["sudo", "cp", "-p", str(_place(folder, path)), str(path)])
        subprocess.run(["sudo", "killall", "-9", READERS[path]])

    return [path for path in changed if _content(path) != _content(_place(folder, path))]


# Ends the programs that hold the settings of the user and the state of the Dock in memory, and waits until the Dock is
# back. Returns what is missing then.
def restart_programs() -> list[str]:
    subprocess.run(["killall", "-9", "cfprefsd"])
    before = _docks()
    subprocess.run(["killall", "-9", "Dock"])
    limit = time.monotonic() + DOCK_SECONDS

    while time.monotonic() < limit:
        if _docks() - before:
            time.sleep(SETTLE_SECONDS)
            return []

        time.sleep(1)

    return ["a Dock that did not start again"]


# The keys of the running processes of the Dock.
def _docks() -> set[str]:
    return {key(process) for process in running() if process.info["exe"] == DOCK}