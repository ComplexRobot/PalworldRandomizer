# One step of system_checks.py.
from dataclasses import dataclass, field

from beside import Beside

WINDOWS = "Windows"
LINUX = "Linux"
MACOS = "macOS"
SYSTEMS = (WINDOWS, LINUX, MACOS)

# The part with the steps that test the desktop app on a Mac.
DESKTOP = "desktop"


# One step: its name, its command, the part and the systems to which it belongs, whether it needs that no step before it
# failed or that certain ones passed, whether it only downloads, the window manager of the desktop session in which it
# runs on Linux, the folder in which it runs, the variables that it gets, the minutes after which it ends and fails, and
# how it runs beside others on a Mac, which then decides alone what it needs. Without the last it runs alone there, as
# every step does on the other systems. An argument may name a variable of an earlier step as ${NAME}.
@dataclass(frozen=True)
class Step:
    name: str
    command: list[str]
    part: str = DESKTOP
    systems: tuple[str, ...] = SYSTEMS
    needs_all: bool = False
    needs: tuple[str, ...] = ()
    is_download: bool = False
    session: str | None = None
    folder: str = "."
    environment: dict[str, str] = field(default_factory=dict)
    minutes: float | None = None
    beside: Beside | None = None
