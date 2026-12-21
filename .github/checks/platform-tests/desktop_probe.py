# Usage: python3 -B -W error .github/checks/platform-tests/desktop_probe.py <executable> <log file>
# Records what the Photino on WebAssembly trial asks about input and test access on the runner's system, for the pull
# request's tables; it judges nothing and exits 0 once the host started. Starts the host through the platform driver
# and waits for the renderer's first drawn update. Test access: reads the controls through the system's accessibility
# interface, finds the text boxes, clicks the first, types TYPED and reads its value and caret again. Keys: presses
# each key of KEYS for the system with real input, then each side button, and reads from the host's output whether the
# page got it, whether the host still runs and how many controls are named NEW_TAB. Prints each result, and writes
# them with the host's output to the log file.
import sys
import tempfile
import time
from collections.abc import Callable
from pathlib import Path

from driver.clock import Clock
from driver.control import Control
from driver.key import Key
from driver.mouse_button import MouseButton
from driver.role import Role
from driver.target import Target

DRAWN = "The renderer drew its first update."
GOT = "The page got "
TYPED = "alpha"
NEW_TAB = "New Tab"
LIMIT_SECONDS = 60
SETTLE_SECONDS = 1.5
POLL_SECONDS = 0.2
OUTPUT_NAME = "desktop-probe-output.txt"
MAC_KEYS = ((Key.COMMAND, "t"), (Key.COMMAND, "w"), (Key.COMMAND, Key.SHIFT, "t"), (Key.CONTROL, Key.TAB),
    (Key.COMMAND, "["), (Key.COMMAND, "]"), (Key.COMMAND, "r"))
OTHER_KEYS = ((Key.CONTROL, "t"), (Key.CONTROL, "w"), (Key.CONTROL, Key.SHIFT, "t"), (Key.CONTROL, Key.TAB),
    (Key.CONTROL, "r"), (Key.CONTROL, "p"), (Key.CONTROL, "f"))
SIDE_BUTTONS = (1, 2)


# The target of the system this script runs on, and the call that presses and releases side button 1 or 2 where the
# pointer is.
def target_for(executable: Path, clock: Clock) -> tuple[Target, Callable[[int], None]]:
    if sys.platform == "win32":
        from windows import win32
        from windows.input_record import InputRecord
        from windows.windows_app_process import WindowsAppProcess
        from windows.windows_target import windows_target

        def windows_side(number: int) -> None:
            records = [InputRecord(type=0), InputRecord(type=0)]
            records[0].event.mouse = InputRecord.Mouse(mouseData=number, dwFlags=0x0080)
            records[1].event.mouse = InputRecord.Mouse(mouseData=number, dwFlags=0x0100)
            win32.send_input(records)

        return windows_target(WindowsAppProcess(executable, clock), clock), windows_side

    if sys.platform == "darwin":
        from macos.mac_desktop import mac_desktop
        desktop = mac_desktop(executable, clock)

        def mac_side(number: int) -> None:
            where = desktop.graphics.pointer()
            desktop.graphics.post_mouse(25, where, number + 2, 1, 0)
            desktop.graphics.post_mouse(26, where, number + 2, 1, 0)

        return desktop.target, mac_side

    from Xlib import X

    from linux.accessible_frames import AccessibleFrames
    from linux.app_windows import AppWindows
    from linux.atspi_control_reader import AtspiControlReader
    from linux.linux_app_process import LinuxAppProcess
    from linux.linux_target import error_log_path
    from linux.x11_window_reader import X11WindowReader
    from linux.x_server import XServer
    from linux.xtest_input_device import XTestInputDevice
    server = XServer()
    windows = AppWindows(server)
    app = LinuxAppProcess(executable, error_log_path(), Path(tempfile.gettempdir()) / OUTPUT_NAME, clock,
        windows.shows_one)

    def linux_side(number: int) -> None:
        server.fake_input(X.ButtonPress, number + 7)
        server.fake_input(X.ButtonRelease, number + 7)

    target = Target(XTestInputDevice(server), AtspiControlReader(AccessibleFrames(), app),
        X11WindowReader(server, windows, app), app)
    return target, linux_side


# The host's output so far.
def output_of(target: Target) -> str:
    return "\n".join(target.app.logs().values())


# The value of the call, or the type and text of the exception it raised.
def attempt[Value](call: Callable[[], Value]) -> Value | str:
    try:
        return call()
    except Exception as error:
        return f"failed with {type(error).__name__}: {error}"


# The text boxes among the controls.
def text_boxes(root: Control) -> list[Control]:
    return [control for control in root.walk() if control.role is Role.TEXT_BOX]


# Reads the controls, clicks the first text box, types into it and reads it again. Returns the result lines.
def probe_test_access(target: Target) -> list[str]:
    root = attempt(target.control_reader.read_controls)

    if isinstance(root, str):
        return [f"Read the controls: {root}"]

    lines = [f"Read the controls: {sum(1 for _ in root.walk())} controls, roles "
        f"{sorted({control.role.value for control in root.walk()})}"]
    boxes = text_boxes(root)
    lines.append(f"Text boxes: {[(box.name, box.value, box.caret) for box in boxes]}")

    if not boxes:
        return lines

    center = boxes[0].bounds.center
    lines.append(f"Click the first text box at {center}: {attempt(lambda: target.input_device.move_pointer(center))}, "
        f"{attempt(lambda: target.input_device.click(MouseButton.LEFT, 1))}")
    time.sleep(SETTLE_SECONDS)
    lines.append(f"Type {TYPED!r}: {attempt(lambda: target.input_device.type_text(TYPED))}")
    time.sleep(SETTLE_SECONDS)
    after = attempt(target.control_reader.read_controls)
    read = after if isinstance(after, str) else [(box.value, box.caret, box.focused) for box in text_boxes(after)]
    lines.append(f"Text boxes after typing, value, caret and focus: {read}")
    return lines


# The count of controls named NEW_TAB, or why it could not be read.
def tab_count(target: Target) -> int | str:
    root = attempt(target.control_reader.read_controls)
    return root if isinstance(root, str) else sum(1 for control in root.walk() if control.name == NEW_TAB)


# Presses the keys in order and releases them in reverse order.
def press(target: Target, keys: tuple[Key | str, ...]) -> None:
    for key in keys:
        target.input_device.press_key(key)

    for key in reversed(keys):
        target.input_device.release_key(key)


# The lines of the host's output after the first count characters that tell what the page got.
def got_since(target: Target, count: int) -> list[str]:
    return [line for line in output_of(target)[count:].splitlines() if line.startswith(GOT)]


# Presses each key and side button and returns the result lines.
def probe_keys(target: Target, side: Callable[[int], None]) -> list[str]:
    lines = []

    for keys in MAC_KEYS if sys.platform == "darwin" else OTHER_KEYS:
        name = "+".join(key.value if isinstance(key, Key) else key for key in keys)
        before = len(output_of(target))
        pressed = attempt(lambda: press(target, keys))
        time.sleep(SETTLE_SECONDS)
        lines.append(f"{name}: press {pressed}; page got {got_since(target, before)}; host runs "
            f"{target.app.is_running()}; controls named {NEW_TAB!r}: {tab_count(target)}")

    window = attempt(target.window_reader.read_window)

    if not isinstance(window, str):
        attempt(lambda: target.input_device.move_pointer(window.bounds.center))

    for number in SIDE_BUTTONS:
        before = len(output_of(target))
        pressed = attempt(lambda: side(number))
        time.sleep(SETTLE_SECONDS)
        lines.append(f"Side button {number}: press {pressed}; page got {got_since(target, before)}; host runs "
            f"{target.app.is_running()}")

    return lines


# Waits until the renderer reports its first drawn update, and returns whether it did within the limit.
def wait_for_drawn(target: Target) -> bool:
    deadline = time.monotonic() + LIMIT_SECONDS

    while DRAWN not in output_of(target):
        if time.monotonic() >= deadline or not target.app.is_running():
            return False

        time.sleep(POLL_SECONDS)

    return True


# Starts the host, records test access and keys, and writes the results and the output to the log file.
def main(executable: Path, log: Path) -> int:
    target, side = target_for(executable, Clock())
    lines = [f"Start: {attempt(target.app.start)}", f"First drawn update: {wait_for_drawn(target)}"]

    try:
        lines += probe_test_access(target)
        lines += probe_keys(target, side)
    finally:
        target.app.stop()
        lines += ["Output of the host:", output_of(target)]
        print("\n".join(lines))
        log.parent.mkdir(parents=True, exist_ok=True)
        log.write_text("\n".join(lines), encoding="utf-8")

    return 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1]).resolve(), Path(sys.argv[2])))
