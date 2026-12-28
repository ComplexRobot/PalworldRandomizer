from __future__ import annotations

import enum
from types import SimpleNamespace

from fakes.fake_bus_error import FakeBusError

PATH = "/org/a11y/atspi/accessible/93cdc622_700a_4da4_8ee2_a0f31d88abf2"
NO_CONTROL = f"Object does not exist at path \u201c{PATH}\u201d"

# The only state that libatspi gives for a control that is gone.
DEFUNCT = "defunct"

# The text of the bridge of ATK for a control that left.
NO_CONTROL_OF_ATK = ('Method "GetExtents" with signature "u" on interface "org.a11y.atspi.Component" could not be '
    f"processed as object {PATH} does not exist\n")


# The text of GDBus for a control that left while a call of the interface waited, or that lacks the interface.
def no_interface(name: str) -> str:
    return f"No such interface \u201corg.a11y.atspi.{name}\u201d on object at path {PATH}"


# A control on the accessibility bus with the calls of libatspi that the Linux driver makes. A call of a method that
# errors names fails with that error, each time, and one that first_errors names only the first time. A call of the
# method leaves_during fails with leaving, and from then on the control has left: its parent lists it no more, and each
# call fails as for a control that is not there.
class FakeAccessible:
    # Holds the children. The process id is that of an application. The text is that of a text box or of a control that
    # shows one, and the offset of the caret is that of a text box, which reports -1 for no caret. With
    # lists_children_when_asked, the control lists its children only after a call of get_attributes, as in Chrome.
    def __init__(self, role: enum.Enum | None = None, name: str = "", *children: FakeAccessible,
        process_id: int = 0) -> None:
        self._role = role
        self._name = name
        self._children = list(children)
        self._process_id = process_id
        self._gone = False
        self.text = ""
        self.number = 0.0
        self.caret_offset = -1
        self.states: set[str] = set()
        self.attributes: dict[str, str] = {}
        self.errors: dict[str, FakeBusError] = {}
        self.first_errors: dict[str, FakeBusError] = {}
        self.lists_children_when_asked = False
        self.leaves_during = ""
        self.leaving = FakeBusError(NO_CONTROL)
        self.calls: list[str] = []

    # Does nothing, since the control keeps no cache.
    def clear_cache(self) -> None:
        pass

    # The id of the application's process.
    def get_process_id(self) -> int:
        self._answer("get_process_id")
        return self._process_id

    # The role.
    def get_role(self) -> enum.Enum | None:
        self._answer("get_role")
        return self._role

    # The name.
    def get_name(self) -> str:
        self._answer("get_name")
        return self._name

    # The attributes.
    def get_attributes(self) -> dict[str, str]:
        self._answer("get_attributes")
        return self.attributes

    # The control itself when it has a text, as its interface for texts, else None.
    def get_text_iface(self) -> FakeAccessible | None:
        return self if self.text else None

    # The place on the screen.
    def get_extents(self, kind: str) -> SimpleNamespace:
        self._answer("get_extents")
        return SimpleNamespace(x=0, y=0, width=10, height=10)

    # The states, or DEFUNCT alone for a call that fails, as in libatspi.
    def get_state_set(self) -> SimpleNamespace:
        states = {DEFUNCT} if self._loses("get_state_set") else self.states
        return SimpleNamespace(contains=lambda state: state in states)

    # The text from the start offset to the end offset, or to the end of the text for -1.
    def get_text(self, start: int, end: int) -> str:
        self._answer("get_text")
        return self.text[start:] if end == -1 else self.text[start:end]

    # The number of a number box.
    def get_current_value(self) -> float:
        self._answer("get_current_value")
        return self.number

    # The offset of the caret.
    def get_caret_offset(self) -> int:
        self._answer("get_caret_offset")
        return self.caret_offset

    # The number of children that have not left, or -1 for a call that fails, as in libatspi.
    def get_child_count(self) -> int:
        return -1 if self._loses("get_child_count") else len(self._present())

    # The child at the index among those that have not left, or None for a call that fails, as in libatspi.
    def get_child_at_index(self, index: int) -> FakeAccessible | None:
        return None if self._loses("get_child_at_index") else self._present()[index]

    # Adds the child after the others.
    def add_child(self, child: FakeAccessible) -> None:
        self._children.append(child)

    # The children that have not left and that the control lists.
    def _present(self) -> list[FakeAccessible]:
        if self.lists_children_when_asked and "get_attributes" not in self.calls:
            return []

        return [child for child in self._children if not child._gone]

    # Notes the call of the method and fails when the method or the control does.
    def _answer(self, method: str) -> None:
        self.calls.append(method)

        if self._gone:
            raise FakeBusError(NO_CONTROL)

        if method == self.leaves_during:
            self._gone = True
            raise self.leaving

        if method in self.first_errors:
            raise self.first_errors.pop(method)

        if method in self.errors:
            raise self.errors[method]

    # Notes the call of the method and returns whether it fails.
    def _loses(self, method: str) -> bool:
        try:
            self._answer(method)
        except FakeBusError:
            return True

        return False
