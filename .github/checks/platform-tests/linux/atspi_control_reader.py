from driver.control import Control
from driver.control_left_error import ControlLeftError
from driver.number_text import number_text
from driver.rectangle import Rectangle
from driver.repeating_control_reader import RepeatingControlReader
from driver.role import Role
from driver.window_owner import WindowOwner
from linux.accessible_windows import AccessibleWindows, children
from linux.atspi import Atspi
from linux.bus_calls import control_call

ROLES = {
    Atspi.Role.DOCUMENT_FRAME: Role.DOCUMENT,
    Atspi.Role.DOCUMENT_WEB: Role.DOCUMENT,
    Atspi.Role.PUSH_BUTTON: Role.BUTTON,
    Atspi.Role.TOGGLE_BUTTON: Role.BUTTON,
    Atspi.Role.PAGE_TAB_LIST: Role.TAB_LIST,
    Atspi.Role.PAGE_TAB: Role.TAB,
    Atspi.Role.ENTRY: Role.TEXT_BOX,
    Atspi.Role.COMBO_BOX: Role.COMBO_BOX,
    Atspi.Role.SEPARATOR: Role.SEPARATOR,
    Atspi.Role.SPIN_BUTTON: Role.NUMBER_BOX,
    Atspi.Role.CHECK_BOX: Role.CHECK_BOX,
}

# The attribute with the role that the page gives a control. The bus lists a switch as a toggle button, as it lists a
# button that opens a list.
PAGE_ROLE = "xml-roles"

WHOLE_TEXT = (0, -1)

# The attribute in which Firefox gives the name of the choice that a dropdown shows, whose choices it does not list
# while the dropdown is closed.
VALUE_TEXT = "valuetext"

# The attribute in which Chrome gives the place of the choice that a dropdown shows, the first one being 1. When the
# page changes a closed dropdown by itself, Chrome tells the new choice there alone and marks none as selected.
PLACE_OF_CHOICE = "posinset"

# The offset that a text box reports in place of a caret's.
NO_CARET = -1


# Reads the live controls of one window of the app's process from the AT-SPI accessibility bus: its frame, a dialog for
# files, the open list of such a dialog or an alert, with every control it holds, each with its role, name, place on the
# screen, focus and selection, and for a text box its text and caret from the AT-SPI text interface. A row of a menu
# with a check mark counts as selected, and so does a switch or a check box that is on. A document is one that the
# window shows, since Firefox also lists the pages of its other tabs. A control without a name that holds no other is
# named by its text, because Firefox lists a text only as that of the control around it. The value of a dropdown is the
# name of the choice that it shows, and that of a number box its number.
class AtspiControlReader(RepeatingControlReader):
    # Reads the one window of the app's process among the windows.
    def __init__(self, windows: AccessibleWindows, app: WindowOwner) -> None:
        self._windows = windows
        self._app = app

    # RepeatingControlReader: the frame, dialog, list or alert of the app with its controls. Fails unless the app has
    # exactly one on the bus. Asks for the attributes of the window first, as a screen reader does, because Chrome lists
    # what a frame holds only once it was asked for them.
    def _read_once(self) -> Control:
        frame = self._windows.only_window(self._app.process_id)

        with control_call("ask for the attributes of the app's frame", frame):
            frame.get_attributes()

        return _control(frame)


# The place of the caret in the value of the text box, or None when the text box reports none. WebKitGTK also reports
# none for an empty text box with the caret in it, where the caret has only one place.
def _caret(text_box: Atspi.Accessible, value: str) -> int | None:
    offset = Atspi.Text.get_caret_offset(text_box)

    if offset != NO_CARET:
        return offset

    return None if value else 0


# The whole text of the accessible, without a look whether it has the AT-SPI text interface.
def _whole_text(accessible: Atspi.Accessible) -> str:
    return Atspi.Text.get_text(accessible, *WHOLE_TEXT)


# The text of the accessible, empty when it has none.
def _text(accessible: Atspi.Accessible) -> str:
    return _whole_text(accessible) if accessible.get_text_iface() is not None else ""


# The text of a text box or the number of a number box. Empty for the other roles.
def _value(accessible: Atspi.Accessible, role: Role) -> str:
    if role is Role.NUMBER_BOX:
        return number_text(Atspi.Value.get_current_value(accessible))

    return _whole_text(accessible) if role is Role.TEXT_BOX else ""


# The role of the accessible, whose states are given.
def _role(accessible: Atspi.Accessible, states: Atspi.StateSet) -> Role:
    listed = accessible.get_role()

    if listed == Atspi.Role.TOGGLE_BUTTON and accessible.get_attributes().get(PAGE_ROLE) == Role.SWITCH.value:
        return Role.SWITCH

    role = ROLES.get(listed, Role.OTHER)
    return Role.OTHER if role is Role.DOCUMENT and not states.contains(Atspi.StateType.SHOWING) else role


# The name of the choice that a dropdown with the attributes and the choices shows: the name or the place that the
# dropdown itself tells, else the choice marked as selected. Empty when it shows none.
def _shown_choice(attributes: dict[str, str], choices: list[Control]) -> str:
    if VALUE_TEXT in attributes:
        return attributes[VALUE_TEXT]

    if PLACE_OF_CHOICE in attributes:
        place = int(attributes[PLACE_OF_CHOICE])
        return next((choice.name for index, choice in enumerate(choices, 1) if index == place), "")

    return next((choice.name for choice in choices if choice.selected), "")


# Whether the list of a dropdown with the states is open, or None when the dropdown does not tell.
def _expanded(states: Atspi.StateSet) -> bool | None:
    return states.contains(Atspi.StateType.EXPANDED) if states.contains(Atspi.StateType.EXPANDABLE) else None


# The control that the accessible reports now, with the controls it holds. Fails with a ControlLeftError when the states
# are those of a control that is gone, which libatspi also gives for a lost answer, without its error.
def _control(accessible: Atspi.Accessible) -> Control:
    with control_call("read the controls of the app's frame", accessible):
        states = accessible.get_state_set()
        role = _role(accessible, states)

        if states.contains(Atspi.StateType.DEFUNCT):
            raise ControlLeftError("a control of the app's frame is gone or did not tell its states")

        extents = accessible.get_extents(Atspi.CoordType.SCREEN)
        text_box = role is Role.TEXT_BOX
        value = _value(accessible, role)
        caret = _caret(accessible, value) if text_box else None
        held = children(accessible)
        attributes = accessible.get_attributes() if role is Role.COMBO_BOX else {}
        name = accessible.get_name() or ("" if held or text_box else _text(accessible))

    controls = tuple(_control(child) for child in held)

    if role is Role.COMBO_BOX:
        choices = [choice for child in controls for choice in child.walk() if not choice.children]
        value = _shown_choice(attributes, choices)
        controls = ()

    return Control(role, name, Rectangle(extents.x, extents.y, extents.width, extents.height), value, caret,
        states.contains(Atspi.StateType.FOCUSED),
        states.contains(Atspi.StateType.SELECTED) or states.contains(Atspi.StateType.CHECKED),
        _expanded(states) if role is Role.COMBO_BOX else None, controls)
