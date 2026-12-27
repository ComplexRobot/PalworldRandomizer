from dataclasses import dataclass

from cases.operating_system import OperatingSystem
from cases.shortcuts import TAB_MODIFIERS
from cases.target_profile import TargetProfile
from driver.key import Key

# The libraries of .NET that a test damages: without the first one the launcher cannot start .NET, and with the second
# one empty the program crashes.
REMOVED_LIBRARY = "System.Private.CoreLib.dll"
EMPTIED_LIBRARY = "System.Runtime.dll"


# The numbers and names in which the live tests of one system differ from those of another.
@dataclass(frozen=True)
class SystemTraits:
    operating_system: OperatingSystem

    # The name of the system in the archives of .NET.
    dotnet_archive: str

    # The seconds for which the pointer rests after the press on an edge of the window.
    edge_hold: float

    # How far below the top of the maximized window a test presses above a tab.
    top_inset: int

    # The seconds for which the pointer at least rests after the press on the move area or the empty strip.
    move_hold: float = 0

    # The pixels by which a moved window may miss its place, and by which each side of a window that fills half of the
    # screen may.
    move_error: int = 0
    half_error: int = 0

    # The libraries of a .NET that a test damages.
    damaged_libraries: tuple[str, ...] = (REMOVED_LIBRARY, EMPTIED_LIBRARY)

    # What the desktop app of the system is to the shared cases.
    @property
    def profile(self) -> TargetProfile:
        return TargetProfile(f"{self.operating_system.value} desktop", self.operating_system, None)

    # The key that the shortcuts of the tabs take.
    @property
    def modifier(self) -> Key:
        return TAB_MODIFIERS[self.operating_system]
