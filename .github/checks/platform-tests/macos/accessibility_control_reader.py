from driver.control import Control
from driver.control_left_error import ControlLeftError
from driver.number_text import number_text
from driver.repeating_control_reader import RepeatingControlReader
from driver.role import Role
from macos.accessibility import Accessibility, Element
from macos.accessibility_attributes import (BUTTON_ROLE, CHILDREN, DESCRIPTION, FOCUSED, FULL_SCREEN_BUTTON, POSITION,
    ROLE, ROLE_DESCRIPTION, SELECTED, SIZE, SUBROLE, TEXT_RANGE, TITLE, VALUE, WINDOW_ROLE, ZOOM_BUTTON)
from macos.control_window import ControlWindow
from macos.core_foundation import CoreFoundation
from macos.no_answer import NoAnswer
from macos.places import NO_AREA, area_of

ATTRIBUTES = (ROLE, SUBROLE, TITLE, DESCRIPTION, VALUE, POSITION, SIZE, FOCUSED, SELECTED, TEXT_RANGE, CHILDREN,
    ROLE_DESCRIPTION)
STATIC_TEXT = "AXStaticText"
UNKNOWN_SUBROLE = "AXUnknown"
# The role of each accessibility role that maps to one other than OTHER. A tab is a radio button to the system: AppKit
# gives it the subrole AXTabButton and WebKit gives it none. So an option of a setting counts as a tab too.
ROLES = {
    WINDOW_ROLE: Role.DOCUMENT,
    "AXWebArea": Role.DOCUMENT,
    BUTTON_ROLE: Role.BUTTON,
    "AXTabGroup": Role.TAB_LIST,
    "AXRadioButton": Role.TAB,
    "AXTextField": Role.TEXT_BOX,
    "AXTextArea": Role.TEXT_BOX,
    "AXPopUpButton": Role.COMBO_BOX,
    "AXSplitter": Role.SEPARATOR,
    "AXIncrementor": Role.NUMBER_BOX,
}
# The subrole that tells a switch from a check box.
SWITCH_SUBROLE = "AXSwitch"
# The roles of the controls with a value.
VALUE_ROLES = (Role.TEXT_BOX, Role.COMBO_BOX, Role.NUMBER_BOX)
# The accessibility roles of what gives the value 1 while it is chosen or on: a tab, a row of a menu with a check mark,
# and a check box or a switch.
CHOICES = ("AXRadioButton", "AXMenuItem", "AXCheckBox")
# The name that the driver gives each button of the window by its subrole. The green button is one for full screen, or
# one that zooms while Option is down and in a window without full screen.
WINDOW_BUTTONS = {
    "AXCloseButton": "Close",
    "AXMinimizeButton": "Minimize",
    FULL_SCREEN_BUTTON: "Maximize",
    ZOOM_BUTTON: "Maximize",
}
# The roles whose name comes from the texts they hold when the system gives them none.
NAMED_FROM_CONTENT = (Role.TAB, Role.BUTTON)


# Reads a window's controls from the accessibility interface. The window is the root. An element of no mapped
# role that has no name, value or state of its own, such as a layout group, gives way to the elements it holds. A
# static text is named by its text, and a tab or button with no name of its own by the texts it holds. A control is
# focused when it says so or when the app names it as the element that has the keys.
class AccessibilityControlReader(RepeatingControlReader):
    # Reads the window's elements through the accessibility calls.
    def __init__(self, accessibility: Accessibility, core: CoreFoundation, window: ControlWindow) -> None:
        self._accessibility = accessibility
        self._core = core
        self._window = window

    # RepeatingControlReader: the window with the controls it holds, as the system reports them now.
    def _read_once(self) -> Control:
        with self._window.element() as window, self._window.focused_element() as focused:
            controls = self._controls(window, focused)

        return controls[0] if controls else Control(Role.DOCUMENT, "", NO_AREA)

    # The control of the element with the controls it holds, or those controls alone when the element gives way to
    # them. Nothing for an element that no longer exists.
    def _controls(self, element: Element, focused: Element | None) -> tuple[Control, ...]:
        with self._accessibility.attributes(element, ATTRIBUTES) as values:
            if values is None:
                return ()

            children = values[CHILDREN]
            held = tuple(control for child in (children if isinstance(children, list) else [])
                for control in self._child(element, child, focused))
            has_keys = values[FOCUSED] is True or (focused is not None and self._core.equal(element, focused))

        return _control(values, has_keys, held)

    # The controls of the child of the element. Fails with a ControlLeftError that names the unanswered call when the
    # child gives no answer and the element still does, as when the page replaced the child after the element was read
    # or while the web process, which answers for the page, is busy.
    def _child(self, element: Element, child: Element, focused: Element | None) -> tuple[Control, ...]:
        try:
            return self._controls(child, focused)
        except NoAnswer as silence:
            with self._accessibility.attributes(element, (ROLE,)):
                raise ControlLeftError(f"a control left the window or its process was busy: {silence}") from silence


# The control of the element with the attribute values, whether it has the keys and the controls it holds, or those
# alone when it gives way.
def _control(values: dict[str, object], focused: bool, held: tuple[Control, ...]) -> tuple[Control, ...]:
    role = Role.SWITCH if values[SUBROLE] == SWITCH_SUBROLE else ROLES.get(values[ROLE], Role.OTHER)
    text = number_text(values[VALUE]) if isinstance(values[VALUE], (int, float)) else _text(values[VALUE])
    name = _name(values, role, held)
    selected = values[SELECTED] is True or (values[ROLE] in CHOICES and values[VALUE] == 1)

    if role == Role.OTHER and not name and not focused and not selected:
        return held

    text_range = values[TEXT_RANGE]
    caret = int(text_range[0]) if role == Role.TEXT_BOX and isinstance(text_range, tuple) else None
    return (Control(role, name, area_of(values), text if role in VALUE_ROLES else "", caret, focused, selected,
        children=() if role == Role.COMBO_BOX else held),)


# The driver's name for a button of the window; for others the element's title or description; for a static text its
# text; for a tab or button with neither, the names of the static texts it holds; for another system control with a
# subrole, its role description.
def _name(values: dict[str, object], role: Role, held: tuple[Control, ...]) -> str:
    own = WINDOW_BUTTONS.get(values[SUBROLE]) or _text(values[TITLE]) or _text(values[DESCRIPTION])

    if own:
        return own

    if values[ROLE] == STATIC_TEXT:
        return _text(values[VALUE])

    content = " ".join(control.name for parent in held for control in parent.walk() if control.name)

    if role in NAMED_FROM_CONTENT and content:
        return content

    named_by_system = values[SUBROLE] not in (None, UNKNOWN_SUBROLE)
    return _text(values[ROLE_DESCRIPTION]) if named_by_system else ""


# The value when it is a text, empty otherwise.
def _text(value: object) -> str:
    return value if isinstance(value, str) else ""
