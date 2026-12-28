import enum
from types import ModuleType, SimpleNamespace

from fakes.fake_accessible import DEFUNCT, FakeAccessible
from fakes.fake_bus_error import FakeBusError


# The roles that the Linux driver names, and SECTION, MENU and MENU_ITEM, which it does not.
class Role(enum.Enum):
    FRAME = enum.auto()
    DOCUMENT_FRAME = enum.auto()
    DOCUMENT_WEB = enum.auto()
    SECTION = enum.auto()
    PUSH_BUTTON = enum.auto()
    TOGGLE_BUTTON = enum.auto()
    PAGE_TAB_LIST = enum.auto()
    PAGE_TAB = enum.auto()
    ENTRY = enum.auto()
    COMBO_BOX = enum.auto()
    SEPARATOR = enum.auto()
    SPIN_BUTTON = enum.auto()
    CHECK_BOX = enum.auto()
    MENU = enum.auto()
    MENU_ITEM = enum.auto()


# The modules by name that stand in for PyGObject, so that the Linux driver loads without it. The accessibility bus
# holds the desktop.
def fake_bindings(desktop: FakeAccessible) -> dict[str, ModuleType]:
    bindings = ModuleType("gi")
    repository = ModuleType("gi.repository")
    bindings.require_version = lambda namespace, version: None
    bindings.repository = repository
    repository.GLib = SimpleNamespace(Error=FakeBusError)
    repository.Atspi = SimpleNamespace(Accessible=FakeAccessible, Text=FakeAccessible, Value=FakeAccessible,
        Role=Role,
        CoordType=SimpleNamespace(SCREEN="screen"),
        StateSet=SimpleNamespace,
        StateType=SimpleNamespace(FOCUSED="focused", SELECTED="selected", CHECKED="checked", SHOWING="showing",
            EXPANDABLE="expandable", EXPANDED="expanded", DEFUNCT=DEFUNCT),
        get_desktop=lambda index: desktop)
    return {"gi": bindings, "gi.repository": repository}
