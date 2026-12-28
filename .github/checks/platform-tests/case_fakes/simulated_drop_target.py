from case_fakes.fault import Fault
from case_fakes.region_kind import RegionKind
from case_fakes.simulated_parts import SimulatedParts
from cases.drag_kind import DragKind
from cases.operating_system import OperatingSystem
from cases.target_profile import TargetProfile
from driver.point import Point


# What the page of the simulated app does with a value that a user drops from another program. A dropped address opens
# under the matching fault alone, in the place of the app.
class SimulatedDropTarget:
    # Starts with no opened address. In the desktop app of Windows and macOS, the host keeps a dropped text from the
    # page unless the matching fault is planted.
    def __init__(self, parts: SimulatedParts, profile: TargetProfile, faults: frozenset[Fault]) -> None:
        self._parts = parts
        self._faults = faults
        self._refuses_text = Fault.SEARCH_BOX_REFUSES_A_DROPPED_TEXT in faults or (profile.is_desktop
            and profile.operating_system is not OperatingSystem.LINUX
            and Fault.HOST_LEAVES_A_DROPPED_TEXT_TO_THE_PAGE not in faults)
        self.opened_address: str | None = None

    # Takes the value of the kind that a user drops at the point: the search box takes a text, unless the host keeps it
    # from the page, and nothing else happens.
    def take(self, kind: DragKind, value: str, point: Point) -> None:
        region = self._parts.layout().region_at(point)
        on_search_box = region is not None and region.kind == RegionKind.SEARCH_BOX

        match kind:
            case DragKind.TEXT if on_search_box and not self._refuses_text:
                self._parts.typing.type_text(value)
            case DragKind.ADDRESS if on_search_box and Fault.DROPPED_ADDRESS_GOES_INTO_THE_SEARCH_BOX in self._faults:
                self._parts.typing.type_text(value)
            case DragKind.ADDRESS if Fault.DROPPED_ADDRESS_REPLACES_THE_APP in self._faults:
                self.opened_address = value
