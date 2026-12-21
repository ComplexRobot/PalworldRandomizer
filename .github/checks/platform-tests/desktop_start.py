# Usage: python3 -B -W error .github/checks/platform-tests/desktop_start.py <executable> <log file>
# Starts the desktop host at the path through the platform driver of the system it runs on and passes once the host
# shows one visible window titled TITLE, not minimized, within START_LIMIT_SECONDS of its start, the renderer reports
# its first drawn update in the host's output within that same limit, and the host then runs SETTLE_SECONDS more without
# an uncaught error. An uncaught error is a new entry in the app's error log, which the driver reads, or a line of the
# host's output that starts with one of ERROR_MARKS. On macOS the driver finds the window through the accessibility
# interface as the first window of the process whose role is a standard window. Each failure names its kind: early exit
# when the host exits before its window shows or before its first update, hidden UI when it runs without a visible
# window at the limit or its window is untitled, invisible or minimized, bad state when the renderer draws nothing
# before the limit, and late error for an uncaught error or an exit after the first update. Prints the times of the
# window and the first update, the window's state, the host's output and the errors, writes the host's output, which
# holds its web server's log, to the log file, and stops the host either way.
import sys
import tempfile
import time
from collections.abc import Callable
from pathlib import Path

from driver.app_process import AppProcess
from driver.clock import Clock
from driver.driver_error import DriverError
from driver.show_state import ShowState
from driver.step_failure import StepFailure
from driver.window_reader import WindowReader

TITLE = "Palworld Randomizer"
START_LIMIT_SECONDS = 60
SETTLE_SECONDS = 5
POLL_SECONDS = 0.2
DRAWN = "The renderer drew its first update."
ERROR_MARKS = ("Uncaught error in the page:", "The page sent")
OUTPUT_NAME = "desktop-start-output.txt"


# A failure of the start check, named by its kind.
class StartFailure(Exception):
    # Names the kind and what was seen.
    def __init__(self, kind: str, observed: str) -> None:
        super().__init__(f"{kind}: {observed}")
        self.kind = kind


# The app and the reader of its window, built by the driver of the system this script runs on.
def driver_for(executable: Path, clock: Clock) -> tuple[AppProcess, WindowReader]:
    if sys.platform == "win32":
        from windows.windows_app_process import WindowsAppProcess
        from windows.windows_target import windows_target
        target = windows_target(WindowsAppProcess(executable, clock), clock)
        return target.app, target.window_reader

    if sys.platform == "darwin":
        from macos.mac_desktop import mac_desktop
        target = mac_desktop(executable, clock).target
        return target.app, target.window_reader

    from linux.app_windows import AppWindows
    from linux.linux_app_process import LinuxAppProcess
    from linux.linux_target import error_log_path
    from linux.x11_window_reader import X11WindowReader
    from linux.x_server import XServer
    server = XServer()
    windows = AppWindows(server)
    app = LinuxAppProcess(executable, error_log_path(), Path(tempfile.gettempdir()) / OUTPUT_NAME, clock,
        windows.shows_one)
    return app, X11WindowReader(server, windows, app)


# The host's output, all processes together.
def output_of(app: AppProcess) -> str:
    return "\n".join(app.logs().values())


# The uncaught errors so far: the new entries of the error log and the error lines of the output.
def errors_of(app: AppProcess) -> list[str]:
    lines = [line for line in output_of(app).splitlines() if line.startswith(ERROR_MARKS)]
    return [*app.new_errors(), *lines]


# Waits until the condition holds or the deadline passes, and returns whether it held. Fails as early exit when the
# app exits first.
def wait_for(app: AppProcess, condition: Callable[[], bool], deadline: float) -> bool:
    while not condition():
        if not app.is_running():
            raise StartFailure("early exit", "the host exited before the renderer drew its first update")

        if time.monotonic() >= deadline:
            return False

        time.sleep(POLL_SECONDS)

    return True


# Starts the app, checks its window, its first update and its run, and returns the seconds to the window and to the
# first update.
def check_start(app: AppProcess, reader: WindowReader) -> tuple[float, float]:
    started = time.monotonic()

    try:
        app.start()
    except (DriverError, StepFailure) as failure:
        raise StartFailure("hidden UI" if app.is_running() else "early exit", str(failure)) from failure

    shown = time.monotonic() - started
    window = reader.read_window()
    print(f"Window: {window}")

    if window.title != TITLE or not window.visible or window.show_state is ShowState.MINIMIZED:
        raise StartFailure("hidden UI", f"expected a visible window titled {TITLE!r}, not minimized; saw {window}")

    if not wait_for(app, lambda: DRAWN in output_of(app), started + START_LIMIT_SECONDS):
        raise StartFailure("bad state", f"the renderer drew nothing within {START_LIMIT_SECONDS} seconds")

    drawn = time.monotonic() - started
    time.sleep(SETTLE_SECONDS)

    if not app.is_running():
        raise StartFailure("late error", f"the host exited within {SETTLE_SECONDS} seconds after its first update")

    if errors := errors_of(app):
        raise StartFailure("late error", "the host reported uncaught errors:\n" + "\n".join(errors))

    return shown, drawn


# Runs the check and prints its result, the host's output and its errors, and writes the output to the log file.
def main(executable: Path, log: Path) -> int:
    app, reader = driver_for(executable, Clock())
    status = 1

    try:
        shown, drawn = check_start(app, reader)
        print(f"Startup: the window showed after {shown:.1f} seconds and the renderer drew its first update after "
            f"{drawn:.1f} seconds; the host then ran {SETTLE_SECONDS} more seconds without an uncaught error.")
        status = 0
    except StartFailure as failure:
        print(f"::error::Desktop start failed by {failure}")
    finally:
        app.stop()
        log.parent.mkdir(parents=True, exist_ok=True)
        log.write_text(output_of(app), encoding="utf-8")
        print("Output of the host:")
        print(output_of(app) or "None.")
        print("Uncaught errors:")
        print("\n".join(errors_of(app)) or "None.")

    return status


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1]).resolve(), Path(sys.argv[2])))
