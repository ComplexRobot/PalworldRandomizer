# Trial for #307, never landed. Usage: python3 -B ax_window.py <process id> <seconds>
# Reads the window of the running app with the process id through the macOS driver's own accessibility calls, once a
# second until it finds a standard window titled "Palworld Randomizer" or the seconds pass, and prints each read with
# its time and whether the system trusts this process. Exits 0 once found and 1 otherwise.
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "platform-tests"))

from driver.driver_error import DriverError  # noqa: E402
from macos.accessibility import Accessibility  # noqa: E402
from macos.app_window import AppWindow  # noqa: E402
from macos.core_foundation import CoreFoundation  # noqa: E402

TITLE = "Palworld Randomizer"


# The app started by the trial script, seen through its process id.
class RunningApp:
    # Holds the process id.
    def __init__(self, process_id: int) -> None:
        self.process_id = process_id

    # None while the process runs, and 1 once it is gone.
    def exit_code(self) -> int | None:
        try:
            os.kill(self.process_id, 0)
        except ProcessLookupError:
            return 1

        return None


# Reads the window once and returns its title.
def read_title(accessibility: Accessibility, window: AppWindow) -> object:
    with window.element() as element:
        with accessibility.attributes(element, ("AXTitle",)) as values:
            return (values or {}).get("AXTitle")


# Reads until found or the seconds pass.
def main() -> int:
    process_id, seconds = int(sys.argv[1]), float(sys.argv[2])
    core = CoreFoundation()
    accessibility = Accessibility(core)
    window = AppWindow(accessibility, core, RunningApp(process_id))  # type: ignore[arg-type]
    begin = time.monotonic()

    while time.monotonic() - begin < seconds:
        now = datetime.now(timezone.utc).strftime("%H:%M:%S.%f")[:-3]
        trusted = accessibility.is_trusted()

        try:
            title = read_title(accessibility, window)
            outcome = f"title {title!r}"
        except (DriverError, AssertionError) as error:
            title = None
            outcome = f"{type(error).__name__}: {error}"

        print(f"ax {now} trusted={trusted} {outcome}", flush=True)

        if isinstance(title, str) and TITLE in title:
            print(f"ax found after {time.monotonic() - begin:.1f} s", flush=True)
            return 0

        time.sleep(1)

    print(f"ax not found within {seconds:.0f} s", flush=True)
    return 1


sys.exit(main())
