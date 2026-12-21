# Usage: python3 -B photino_probe.py <Windows, Linux or macOS> <folder> <label=executable>...
# Records, for the desktop host trial of #161, what each executable shows and takes on the platform driver of the
# system, one executable after the other with the same input, and judges nothing. For each it starts the executable
# through the driver, saves a picture of the screen once the window is up, writes the outline of the window's controls,
# finds the one text box, clicks it, types "pal" and reads its value and caret through the system's accessibility
# interface, presses the keys of new tab, close tab and restore tab with the system's modifier and counts the tabs
# after each, as the controls with the tab role or the name New Tab, presses new tab until the tabs wrap and saves a
# picture, then clicks the language list's button and saves a picture of the open menu. Writes what it saw to
# <label>.json in the folder and prints it. Exits 1 only when an executable does not start, and prints the stacks of
# its threads and exits when one executable takes more than 180 seconds. Run it from the top folder of the repository.
import faulthandler
import json
import shutil
import subprocess
import sys
import time
from collections.abc import Callable
from pathlib import Path

from driver.clock import Clock
from driver.control import Control
from driver.driver_error import DriverError
from driver.key import Key
from driver.role import Role
from driver.session import Session
from driver.step_failure import StepFailure
from driver.target import Target

TYPED = "pal"
WAIT_SECONDS = 5
SETTLE_SECONDS = 1
WRAP_PRESSES = 8
MENU_NAME = "\uf2a3"
HANG_SECONDS = 180
READY_SECONDS = 30
NEW_TAB = "New Tab"


# The driver of the system for the executable.
def target_of(system: str, executable: Path, clock: Clock) -> Target:
    if system == "Windows":
        from windows.windows_app_process import WindowsAppProcess
        from windows.windows_target import windows_target
        return windows_target(WindowsAppProcess(executable, clock), clock)

    if system == "Linux":
        from linux.linux_target import linux_target
        from linux.x_server import XServer
        return linux_target(XServer(), executable, clock)

    from macos.mac_desktop import mac_desktop
    return mac_desktop(executable, clock).target


# Saves a picture of the screen to the file.
def picture(file: Path) -> str:
    done = subprocess.run([shutil.which("bash") or "bash", ".github/checks/screenshot.sh", str(file)],
        capture_output=True, text=True)
    return file.name if done.returncode == 0 else f"failed: {done.stdout}{done.stderr}"


# The number of controls in the window that are tabs or are named like a new tab.
def tab_count(session: Session) -> int:
    return sum(1 for control in session.read_controls().walk()
        if control.role is Role.TAB or control.name == NEW_TAB)


# Prints the step's name and the time, runs the step and returns what it returns, or the text of its failure.
def attempt(name: str, step: Callable[[], object]) -> object:
    print(f"{time.strftime('%H:%M:%S')} {name}", flush=True)

    try:
        return step()
    except (DriverError, StepFailure) as failure:
        return f"failed: {failure}"


# The text boxes in the window, none while the window holds no control yet.
def text_boxes(session: Session) -> list[Control]:
    try:
        return [control for control in session.read_controls().walk() if control.role is Role.TEXT_BOX]
    except StepFailure:
        return []


# Waits until the window holds a text box and returns the seconds it waited.
def wait_for_text_box(session: Session) -> float:
    started = time.monotonic()
    session.waits.wait_until("find a text box", "a text box in the window", lambda: text_boxes(session),
        lambda boxes: len(boxes) > 0, READY_SECONDS)
    return round(time.monotonic() - started, 2)


# Clicks the one text box, types into it and returns its value and caret as the accessibility interface reports them.
def type_into_text_box(session: Session) -> dict[str, object]:
    boxes = text_boxes(session)

    if not boxes:
        return {"found": False}

    session.actions.click(boxes[0].bounds.center)
    session.actions.type_text(TYPED)
    box = session.waits.wait_until(f"type {TYPED!r}", f"a text box holding {TYPED!r}",
        lambda: text_boxes(session)[:1], lambda read: bool(read) and read[0].value == TYPED, WAIT_SECONDS)[0]
    return {"found": True, "boxes": len(boxes), "value": box.value, "caret": box.caret, "focused": box.focused}


# Presses the keys and returns the tab count before and after, and whether the app still runs.
def press_and_count(session: Session, target: Target, keys: tuple[Key | str, ...]) -> dict[str, object]:
    before = tab_count(session)
    session.actions.press_keys(*keys)
    time.sleep(SETTLE_SECONDS)
    return {"tabs before": before, "tabs after": attempt("count the tabs", lambda: tab_count(session)),
        "app runs": target.app.is_running()}


# Clicks the first button whose name holds the ChevronDown symbol, the language list, and saves a picture of what it
# opens.
def open_menu(session: Session, folder: Path, label: str) -> str:
    named: list[Control] = [control for control in session.read_controls().walk()
        if control.role is Role.BUTTON and MENU_NAME in control.name]

    if not named:
        return f"no button named {MENU_NAME!r}"

    session.actions.click(named[0].bounds.center)
    time.sleep(SETTLE_SECONDS)
    return picture(folder / f"{label}-3-menu.png")


# Sends the probe's input to the started app and adds what it saw to seen.
def probe(system: str, folder: Path, label: str, session: Session, target: Target, seen: dict[str, object]) -> None:
    modifier = Key.COMMAND if system == "macOS" else Key.CONTROL
    seen["seconds until a text box"] = attempt("wait for a text box", lambda: wait_for_text_box(session))
    time.sleep(SETTLE_SECONDS)
    seen["started picture"] = picture(folder / f"{label}-1-started.png")
    outline = attempt("read the outline", lambda: "\n".join(session.read_controls().outline(0)))
    (folder / f"{label}-controls.txt").write_text(str(outline), encoding="utf-8")
    seen["search box"] = attempt("type into the search box", lambda: type_into_text_box(session))

    for name, keys in (("new tab", (modifier, "t")), ("close tab", (modifier, "w")),
        ("restore tab", (modifier, Key.SHIFT, "t"))):
        seen[name] = attempt(name, lambda keys=keys: press_and_count(session, target, keys))

    if system == "macOS":
        seen["back, Command+["] = attempt("back", lambda: press_and_count(session, target, (Key.COMMAND, "[")))

    for _ in range(WRAP_PRESSES):
        attempt("new tab", lambda: session.actions.press_keys(modifier, "t"))

    time.sleep(SETTLE_SECONDS)
    seen["tabs after wrapping"] = attempt("count the tabs", lambda: tab_count(session))
    seen["wrapped tabs picture"] = picture(folder / f"{label}-2-tabs.png")
    seen["menu picture"] = attempt("open the menu", lambda: open_menu(session, folder, label))
    seen["new errors"] = list(target.app.new_errors())


# Records one executable and returns what it saw.
def record(system: str, folder: Path, label: str, executable: Path) -> dict[str, object]:
    clock = Clock()
    target = target_of(system, executable, clock)
    seen: dict[str, object] = {"executable": str(executable)}
    started = time.monotonic()

    try:
        with Session(f"probe {label}", target, clock, sys.stdout) as session:
            seen["seconds until the driver saw the window"] = round(time.monotonic() - started, 2)
            probe(system, folder, label, session, target, seen)
    except (DriverError, StepFailure) as failure:
        seen["failed"] = str(failure)

    return seen


# Records each executable in turn.
def main(system: str, folder: Path, pairs: list[str]) -> int:
    folder.mkdir(parents=True, exist_ok=True)
    status = 0

    for pair in pairs:
        label, executable = pair.split("=", 1)
        faulthandler.dump_traceback_later(HANG_SECONDS, exit=True)
        seen = record(system, folder, label, Path(executable).resolve())
        faulthandler.cancel_dump_traceback_later()

        if "failed" in seen and "started picture" not in seen:
            status = 1

        (folder / f"{label}.json").write_text(json.dumps(seen, indent=2), encoding="utf-8")
        print(f"{label}: {json.dumps(seen, indent=2)}", flush=True)

    return status


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], Path(sys.argv[2]), sys.argv[3:]))
