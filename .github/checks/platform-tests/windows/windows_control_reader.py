from collections.abc import Callable

from driver.control import Control
from driver.control_left_error import ControlLeftError
from driver.rectangle import Rectangle
from driver.repeating_control_reader import RepeatingControlReader
from driver.role import Role
from windows.ui_automation import INTERFACES, COMError, new_automation

CACHED_PROPERTIES = (INTERFACES.UIA_BoundingRectanglePropertyId, INTERFACES.UIA_ControlTypePropertyId,
    INTERFACES.UIA_AriaRolePropertyId, INTERFACES.UIA_ToggleToggleStatePropertyId,
    INTERFACES.UIA_NamePropertyId, INTERFACES.UIA_HasKeyboardFocusPropertyId, INTERFACES.UIA_IsOffscreenPropertyId,
    INTERFACES.UIA_IsTextPatternAvailablePropertyId, INTERFACES.UIA_ValueValuePropertyId,
    INTERFACES.UIA_SelectionItemIsSelectedPropertyId, INTERFACES.UIA_ExpandCollapseExpandCollapseStatePropertyId)
# The role of a control by its type. WAI-ARIA maps a border to a thumb when it takes the keys, and else to a separator.
ROLES = {INTERFACES.UIA_DocumentControlTypeId: Role.DOCUMENT, INTERFACES.UIA_ButtonControlTypeId: Role.BUTTON,
    INTERFACES.UIA_TabControlTypeId: Role.TAB_LIST, INTERFACES.UIA_TabItemControlTypeId: Role.TAB,
    INTERFACES.UIA_EditControlTypeId: Role.TEXT_BOX, INTERFACES.UIA_ComboBoxControlTypeId: Role.COMBO_BOX,
    INTERFACES.UIA_ThumbControlTypeId: Role.SEPARATOR, INTERFACES.UIA_SeparatorControlTypeId: Role.SEPARATOR,
    INTERFACES.UIA_SpinnerControlTypeId: Role.NUMBER_BOX}
# The role that the page gives a switch. The system lists it as a button that can be on.
SWITCH_ROLE = "switch"
# The roles of the controls with a value.
VALUE_ROLES = (Role.TEXT_BOX, Role.COMBO_BOX, Role.NUMBER_BOX)
# Whether the list of a dropdown is open, by its state. Every other state tells nothing about a list.
EXPANDED = {INTERFACES.ExpandCollapseState_Collapsed: False, INTERFACES.ExpandCollapseState_Expanded: True}
WHOLE_TEXT = -1


# Reads the app window's controls from UI Automation's raw view, the whole tree the app reports, in one cross-process
# call per read. Leaves out the title bar that the system adds to every window's tree, whose buttons the app does not
# draw. A document is one that the window shows and that has a name: a browser names its page's document after the page
# and also reports the hidden pages of its other tabs and, as Chrome does, a holder of the page without a name. A
# control's caret comes from its text pattern, and is None when the control offers none.
class WindowsControlReader(RepeatingControlReader):
    # Reads the window that window_handle returns.
    def __init__(self, window_handle: Callable[[], int]) -> None:
        self._automation = new_automation()
        self._window_handle = window_handle

    # RepeatingControlReader: the window's element, with every element below it. Turns the COMError of a call that fails
    # into a ControlLeftError, because calls fail while the app removes an element that is being read.
    def _read_once(self) -> Control:
        handle = self._window_handle()

        try:
            window = self._automation.ElementFromHandleBuildCache(handle, self._cache_request())
            return _control(window, _role(window))
        except COMError as error:
            raise ControlLeftError(f"a call failed, as when a control leaves the window: {error}") from error

    # A request that fetches the read properties of the element and of every element below it in the raw view.
    def _cache_request(self) -> INTERFACES.IUIAutomationCacheRequest:
        request = self._automation.CreateCacheRequest()
        request.TreeFilter = self._automation.RawViewCondition
        request.TreeScope = INTERFACES.TreeScope_Subtree

        for property_id in CACHED_PROPERTIES:
            request.AddProperty(property_id)

        return request


# The control of the element of the role, with the controls of the elements below it but the choices of a dropdown.
def _control(element: INTERFACES.IUIAutomationElement, role: Role) -> Control:
    text_box = role is Role.TEXT_BOX
    has_text = text_box and element.GetCachedPropertyValue(INTERFACES.UIA_IsTextPatternAvailablePropertyId)
    text = element.GetCachedPropertyValue(INTERFACES.UIA_ValueValuePropertyId) if role in VALUE_ROLES else ""
    state = element.GetCachedPropertyValue(INTERFACES.UIA_ExpandCollapseExpandCollapseStatePropertyId)
    bounds = element.CachedBoundingRectangle
    return Control(role,
        element.CachedName or "",
        Rectangle(bounds.left, bounds.top, bounds.right - bounds.left, bounds.bottom - bounds.top),
        text or "",
        _caret(element) if has_text else None,
        bool(element.CachedHasKeyboardFocus),
        element.GetCachedPropertyValue(INTERFACES.UIA_SelectionItemIsSelectedPropertyId) is True
            or element.GetCachedPropertyValue(INTERFACES.UIA_ToggleToggleStatePropertyId) == INTERFACES.ToggleState_On,
        EXPANDED.get(state) if role is Role.COMBO_BOX else None,
        () if role is Role.COMBO_BOX else _children(element))


# The role of the element.
def _role(element: INTERFACES.IUIAutomationElement) -> Role:
    if element.CachedAriaRole == SWITCH_ROLE:
        return Role.SWITCH

    role = ROLES.get(element.CachedControlType, Role.OTHER)
    hidden = role is Role.DOCUMENT and (element.CachedIsOffscreen or not element.CachedName)
    return Role.OTHER if hidden else role


# The controls of the elements right below the element, without the system's title bar.
def _children(element: INTERFACES.IUIAutomationElement) -> tuple[Control, ...]:
    found = element.GetCachedChildren()
    children = [found.GetElement(index) for index in range(found.Length)] if found else []
    return tuple(_control(child, _role(child)) for child in children
        if child.CachedControlType != INTERFACES.UIA_TitleBarControlTypeId)


# The caret's place in the element's text: the length of the text before the end of the first selected range, which is
# empty where only the caret is. None when the element reports no selected range. Fails with a ControlLeftError when the
# element, which had a text pattern when the tree was read, gives none now.
def _caret(element: INTERFACES.IUIAutomationElement) -> int | None:
    pattern = element.GetCurrentPattern(INTERFACES.UIA_TextPatternId)

    if not pattern:
        raise ControlLeftError("the text box left the window while it was read")

    text = pattern.QueryInterface(INTERFACES.IUIAutomationTextPattern)
    selection = text.GetSelection()

    if not selection or selection.Length == 0:
        return None

    end = INTERFACES.TextPatternRangeEndpoint_End
    before_caret = text.DocumentRange
    before_caret.MoveEndpointByRange(end, selection.GetElement(0), end)
    return len(before_caret.GetText(WHOLE_TEXT) or "")
