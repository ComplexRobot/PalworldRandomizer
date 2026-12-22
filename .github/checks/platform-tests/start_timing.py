# Diagnostic only. Usage: python3 -B start_timing.py <executable> <runs> <folder> <label> [uia]
# Launches the executable runs times, the first for 21 seconds and the rest for 5, and prints the timeline that each
# run wrote to the file in PHOTINO_TIMELINE. With uia, it also reads the window's controls through the Windows driver
# from the moment the window shows until a text box appears, and prints the time and the length of each read.
import os
import subprocess
import sys
import time
from pathlib import Path

FIRST_HOLD = 12
HOLD = 5


def uia_reads(executable: Path, timeline: Path) -> None:
    from driver.clock import Clock
    from driver.role import Role
    from windows.windows_app_process import WindowsAppProcess
    from windows.windows_target import windows_target
    os.environ["PHOTINO_TIMELINE"] = str(timeline)
    clock = Clock()
    app = WindowsAppProcess(executable, clock)
    target = windows_target(app, clock)
    print(f"{time.time() * 1000:.0f} uia: launch", flush=True)
    app.start()
    print(f"{time.time() * 1000:.0f} uia: window shown and in the foreground", flush=True)
    deadline = time.time() + 60

    while time.time() < deadline:
        began = time.time()

        try:
            controls = list(target.control_reader.read_controls().walk())
            found = sum(1 for control in controls if control.role is Role.TEXT_BOX)
            read = f"{len(controls)} controls, {found} text boxes"
        except Exception as error:
            found = 0
            read = f"failed: {error}"

        print(f"{began * 1000:.0f} uia: read in {(time.time() - began) * 1000:.0f} ms: {read}", flush=True)

        if found:
            break

        time.sleep(0.1)

    time.sleep(3)
    app.stop()
    print(timeline.read_text(encoding="utf-8") if timeline.exists() else "no timeline", flush=True)


def main(executable: Path, runs: int, folder: Path, label: str, uia: bool) -> None:
    folder.mkdir(parents=True, exist_ok=True)

    for run in range(1, runs + 1):
        timeline = folder / f"timeline-{label}-{run}.txt"
        environment = dict(os.environ, PHOTINO_TIMELINE=str(timeline))

        with (folder / f"output-{label}-{run}.txt").open("wb") as output:
            launched = time.time()
            process = subprocess.Popen([str(executable)], stdout=output, stderr=subprocess.STDOUT, env=environment)
            time.sleep(FIRST_HOLD if run == 1 else HOLD)
            process.kill()
            process.wait()

        print(f"=== {label} run {run}, launched at {launched * 1000:.0f}", flush=True)
        print(timeline.read_text(encoding="utf-8") if timeline.exists() else "no timeline", flush=True)
        time.sleep(2)

    if uia:
        print("=== UI Automation run", flush=True)
        uia_reads(executable, folder / f"timeline-{label}-uia.txt")


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve(), int(sys.argv[2]), Path(sys.argv[3]), sys.argv[4], len(sys.argv) > 5)
