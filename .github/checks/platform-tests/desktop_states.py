# Usage: python3 -B -W error .github/checks/platform-tests/desktop_states.py <executable> <name>
# Starts the desktop app at the executable through this system's driver and saves screenshots of the screen under
# RUNNER_TEMP/desktop-start, named <name>-<state>.png: the started app, the app after TABS presses of the new tab
# shortcut, which wraps the tab strip, and the app with the language menu open. Prints which tab shortcuts of a browser
# reach the app, read from the number of tabs that the accessibility interface reports before and after each press,
# and the outline of the controls it read. Fails only when the app cannot be started or its controls cannot be read.
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

from driver.clock import Clock
from driver.control import Control
from driver.key import Key
from driver.role import Role
from driver.session import Session
from driver.target import Target

TABS = 14
NEW_TAB = "New Tab"
LANGUAGE = "English"
CHEVRON_DOWN = "\uf2a3"
SETTLE_SECONDS = 1
START_SECONDS = 30


# This system's driver for the desktop app at the executable.
def target_for(executable: Path, clock: Clock) -> Target:
    system = platform.system()

    if system == "Linux":
        from linux.linux_target import linux_target
        from linux.x_server import XServer
        return linux_target(XServer(), executable, clock)

    if system == "Windows":
        from windows.windows_app_process import WindowsAppProcess
        from windows.windows_target import windows_target
        return windows_target(WindowsAppProcess(executable, clock), clock)

    from macos.mac_desktop import mac_desktop
    return mac_desktop(executable, clock).target


# Saves a screenshot of the screen as <name>.png in the folder of the desktop start, through the bash on the PATH,
# which on Windows is Git's and not the one in System32 that Windows would start first.
def screenshot(name: str) -> None:
    folder = Path(os.environ["RUNNER_TEMP"], "desktop-start")
    folder.mkdir(parents=True, exist_ok=True)
    subprocess.run([shutil.which("bash") or "bash", ".github/checks/screenshot.sh", str(folder / f"{name}.png")],
        check=True)


# The number of controls named New Tab, which grows by the controls of a tab when one opens.
def tab_count(session: Session) -> int:
    return sum(1 for control in session.read_controls().walk() if control.name == NEW_TAB)


# Presses the keys, waits SETTLE_SECONDS and prints how the number of tabs changed, and whether that is the change of
# the shortcut that the label names.
def probe(session: Session, clock: Clock, label: str, expected: int, *keys: Key | str) -> None:
    before = tab_count(session)
    session.actions.press_keys(*keys)
    clock.sleep(SETTLE_SECONDS)
    after = tab_count(session)
    reached = (after > before) if expected > 0 else (after < before)
    print(f"{label}: tab controls {before} -> {after}, {'reaches the app' if reached else 'does not reach the app'}")


# The button whose name holds the name of the current language or the down chevron of Fluent System Icons that the
# language button shows beside the flag, which opens the language menu.
def language_button(root: Control) -> Control | None:
    return next((control for control in root.walk() if control.role is Role.BUTTON
        and (LANGUAGE in control.name or CHEVRON_DOWN in control.name)), None)


# Starts the app, saves the screenshots and prints the shortcut probes and the controls.
def main(executable: Path, name: str) -> int:
    clock = Clock()
    modifier = Key.COMMAND if platform.system() == "Darwin" else Key.CONTROL

    with Session(name, target_for(executable, clock), clock, sys.stdout) as session:
        session.waits.wait_until("start", "a text box in the app window",
            lambda: [control for control in session.read_controls().walk() if control.role is Role.TEXT_BOX],
            lambda boxes: len(boxes) > 0, START_SECONDS)
        screenshot(f"{name}-started")
        root = session.read_controls()
        print("\n".join(root.outline(0)))
        probe(session, clock, f"{modifier.value}+T", 1, modifier, "t")
        probe(session, clock, f"{modifier.value}+W", -1, modifier, "w")
        probe(session, clock, f"{modifier.value}+Shift+T", 1, modifier, Key.SHIFT, "t")

        for _ in range(TABS):
            session.actions.press_keys(modifier, "t")

        clock.sleep(SETTLE_SECONDS)
        screenshot(f"{name}-wrapped-tabs")
        button = language_button(session.read_controls())

        if button is None:
            print(f"No button named with {LANGUAGE} or the down chevron to open the language menu.")
        else:
            session.actions.click(button.bounds.center)
            clock.sleep(SETTLE_SECONDS)
            screenshot(f"{name}-language-menu")

    return 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1]), sys.argv[2]))
