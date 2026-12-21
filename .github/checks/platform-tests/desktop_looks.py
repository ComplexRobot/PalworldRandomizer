# Usage: python3 -B .github/checks/platform-tests/desktop_looks.py <old executable> <new executable> <output folder>
# Takes the screenshots that the Photino on WebAssembly trial compares, on the runner's system; it judges nothing.
# Starts each app in turn through the platform driver, the old Avalonia desktop app first and the new host second, and
# photographs its window in three states: as started, after a click on the language button, which opens its menu, and,
# after a second click closes it, after NEW_TABS presses of the new-tab key, which wraps the tabs. Each photograph is
# the screen cut to the window's bounds at the screen's own pixels. Then writes each state's two photographs side by
# side with a label above each into <state>.png in the output folder, and prints what it did.
import sys
import tempfile
import time
from pathlib import Path

from PIL import Image, ImageDraw, ImageGrab

from driver.clock import Clock
from driver.control import Control
from driver.key import Key
from driver.mouse_button import MouseButton
from driver.role import Role
from driver.target import Target

NEW_TABS = 11
TOP_ROW_HEIGHT = 48
DRAWN = "The renderer drew its first update."
LIMIT_SECONDS = 60
SETTLE_SECONDS = 3
KEY_GAP_SECONDS = 0.4
LABEL_HEIGHT = 28
GAP = 16
BACKGROUND = (255, 255, 255)
TEXT = (0, 0, 0)
STATES = ("started", "wrapped-tabs", "language-menu")


# The target for the executable on the system this script runs on.
def target_for(executable: Path, clock: Clock) -> Target:
    if sys.platform == "win32":
        from windows.windows_app_process import WindowsAppProcess
        from windows.windows_target import windows_target
        return windows_target(WindowsAppProcess(executable, clock), clock)

    if sys.platform == "darwin":
        from macos.mac_desktop import mac_desktop
        return mac_desktop(executable, clock).target

    from linux.accessible_frames import AccessibleFrames
    from linux.app_windows import AppWindows
    from linux.atspi_control_reader import AtspiControlReader
    from linux.linux_app_process import LinuxAppProcess
    from linux.app_data import error_log_path
    from linux.x11_window_reader import X11WindowReader
    from linux.x_server import XServer
    from linux.xtest_input_device import XTestInputDevice
    server = XServer()
    windows = AppWindows(server)
    app = LinuxAppProcess(executable, error_log_path(), Path(tempfile.mkdtemp()) / "output.txt", clock,
        windows.shows_one)
    return Target(XTestInputDevice(server), AtspiControlReader(AccessibleFrames(), app),
        X11WindowReader(server, windows, app), app)


# The screen cut to the app window's bounds.
def photograph(target: Target) -> Image.Image:
    bounds = target.window_reader.read_window().bounds
    screen = ImageGrab.grab()
    return screen.crop((round(bounds.left), round(bounds.top), round(bounds.left + bounds.width),
        round(bounds.top + bounds.height)))


# The button that opens the language menu: in both apps the leftmost button of the top row's right half, where the
# language, settings and window buttons sit, while one tab is open. None when the controls cannot be read.
def language_button(target: Target) -> Control | None:
    bounds = target.window_reader.read_window().bounds

    try:
        root = target.control_reader.read_controls()
    except Exception as error:
        print(f"Reading the controls failed: {type(error).__name__}: {error}")
        return None

    row = [control for control in root.walk() if control.role is Role.BUTTON
        and control.bounds.center.top < bounds.top + TOP_ROW_HEIGHT
        and control.bounds.center.left > bounds.left + bounds.width / 2]
    print(f"Buttons in the top row's right half: {[(control.name, control.bounds) for control in row]}")
    return min(row, key=lambda control: control.bounds.left, default=None)


# Waits until the new host reports its first drawn update, or until the limit for the old app, which reports none.
def wait_until_drawn(target: Target, reports: bool) -> None:
    deadline = time.monotonic() + LIMIT_SECONDS

    while reports and DRAWN not in "\n".join(target.app.logs().values()) and time.monotonic() < deadline:
        time.sleep(0.2)

    time.sleep(SETTLE_SECONDS)


# Clicks the control and waits for the app to settle.
def click(target: Target, control: Control) -> None:
    target.input_device.move_pointer(control.bounds.center)
    target.input_device.click(MouseButton.LEFT, 1)
    time.sleep(SETTLE_SECONDS)


# Starts the app, photographs it in each state and stops it. Returns the photographs by state.
def photograph_states(executable: Path, reports: bool) -> dict[str, Image.Image]:
    target = target_for(executable, Clock())
    modifier = Key.COMMAND if sys.platform == "darwin" else Key.CONTROL
    photographs = {}

    try:
        target.app.start()
        wait_until_drawn(target, reports)
        photographs[STATES[0]] = photograph(target)
        button = language_button(target)

        if button is not None:
            click(target, button)
            photographs[STATES[2]] = photograph(target)
            click(target, button)

        for _ in range(NEW_TABS):
            target.input_device.press_key(modifier)
            target.input_device.press_key("t")
            target.input_device.release_key("t")
            target.input_device.release_key(modifier)
            time.sleep(KEY_GAP_SECONDS)

        time.sleep(SETTLE_SECONDS)
        photographs[STATES[1]] = photograph(target)
    finally:
        target.app.stop()
        print(f"Output of {executable.name}:\n" + "\n".join(target.app.logs().values()))

    return photographs


# The two photographs side by side, each under its label, on a white ground.
def side_by_side(old: Image.Image, new: Image.Image, labels: tuple[str, str]) -> Image.Image:
    width = old.width + GAP + new.width
    height = LABEL_HEIGHT + max(old.height, new.height)
    joined = Image.new("RGB", (width, height), BACKGROUND)
    draw = ImageDraw.Draw(joined)

    for left, image, label in ((0, old, labels[0]), (old.width + GAP, new, labels[1])):
        draw.text((left + 4, 6), f"{label}, {image.width}x{image.height} screen pixels at 1:1", fill=TEXT)
        joined.paste(image, (left, LABEL_HEIGHT))

    return joined


# Photographs both apps and writes each state's pair.
def main(old: Path, new: Path, output: Path) -> int:
    output.mkdir(parents=True, exist_ok=True)
    old_photographs = photograph_states(old, False)
    new_photographs = photograph_states(new, True)

    for state in STATES:
        if state in old_photographs and state in new_photographs:
            labels = (f"Old Avalonia app, {state}", f"Photino on WebAssembly, {state}")
            side_by_side(old_photographs[state], new_photographs[state], labels).save(output / f"{state}.png")
            print(f"Wrote {output / f'{state}.png'}")
        else:
            print(f"No pair for {state}: old {state in old_photographs}, new {state in new_photographs}")

    return 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), Path(sys.argv[3])))
