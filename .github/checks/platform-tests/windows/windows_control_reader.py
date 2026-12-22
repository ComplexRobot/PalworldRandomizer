import ctypes
from collections.abc import Callable
from ctypes import wintypes

from driver.control import Control
from driver.control_left_error import ControlLeftError
from driver.rectangle import Rectangle
from driver.repeating_control_reader import RepeatingControlReader
from driver.role import Role
from windows import com
from windows.com_error import ComError
from windows.com_object import ComObject
from windows.variant import Variant

UI_AUTOMATION_CLASS = "ff48dba4-60ef-4201-aa87-54103eef594e"
UI_AUTOMATION_INTERFACE = "30cbe57d-d9d0-452a-ab13-7ac5ac4825ee"
TEXT_PATTERN_INTERFACE = "32eba289-3583-42c9-9c59-3b6d9a1e9b6a"

ELEMENT_FROM_HANDLE_BUILD_CACHE = 10
RAW_VIEW_CONDITION = 17
CREATE_CACHE_REQUEST = 20
ADD_PROPERTY = 3
PUT_TREE_SCOPE = 7
PUT_TREE_FILTER = 9
GET_CACHED_PROPERTY_VALUE = 12
GET_CURRENT_PATTERN_AS = 14
GET_CACHED_CHILDREN = 19
CACHED_CONTROL_TYPE = 53
CACHED_NAME = 55
CACHED_HAS_KEYBOARD_FOCUS = 58
CACHED_BOUNDING_RECTANGLE = 75
ARRAY_LENGTH = 3
ARRAY_ELEMENT = 4
GET_SELECTION = 5
DOCUMENT_RANGE = 7
MOVE_ENDPOINT_BY_RANGE = 15
GET_TEXT = 12

BOUNDING_RECTANGLE_PROPERTY = 30001
CONTROL_TYPE_PROPERTY = 30003
NAME_PROPERTY = 30005
HAS_KEYBOARD_FOCUS_PROPERTY = 30008
IS_OFFSCREEN_PROPERTY = 30022
TEXT_PATTERN_AVAILABLE_PROPERTY = 30040
VALUE_PROPERTY = 30045
IS_SELECTED_PROPERTY = 30079
CACHED_PROPERTIES = (BOUNDING_RECTANGLE_PROPERTY, CONTROL_TYPE_PROPERTY, NAME_PROPERTY, HAS_KEYBOARD_FOCUS_PROPERTY,
    IS_OFFSCREEN_PROPERTY, TEXT_PATTERN_AVAILABLE_PROPERTY, VALUE_PROPERTY, IS_SELECTED_PROPERTY)
TEXT_PATTERN = 10014
SUBTREE = 7
RANGE_END = 1
WHOLE_TEXT = -1
TITLE_BAR = 50037
ROLES = {50030: Role.DOCUMENT, 50000: Role.BUTTON, 50018: Role.TAB_LIST, 50019: Role.TAB, 50004: Role.TEXT_BOX}


# Reads the app window's controls from UI Automation's raw view, the whole tree the app reports, in one cross-process
# call per read. Leaves out the title bar that the system adds to every window's tree, whose buttons the app does not
# draw. A document is one that the window shows and that has a name: a browser names its page's document after the page
# and also reports the hidden pages of its other tabs and, as Chrome does, a holder of the page without a name. A
# control's caret comes from its text pattern, and is None when the control offers none.
class WindowsControlReader(RepeatingControlReader):
    # Reads the window that window_handle returns.
    def __init__(self, window_handle: Callable[[], int]) -> None:
        com.initialize()
        self._automation = ComObject.create(UI_AUTOMATION_CLASS, UI_AUTOMATION_INTERFACE, "IUIAutomation")
        self._window_handle = window_handle

    # RepeatingControlReader: the window's element, with every element below it. Turns the ComError of a call that fails
    # into a ControlLeftError, because calls fail while the app removes an element that is being read.
    def _read_once(self) -> Control:
        try:
            return self._read_tree()
        except ComError as error:
            raise ControlLeftError(f"a call failed, as when a control leaves the window: {error}") from error

    # The window's element, with every element below it.
    def _read_tree(self) -> Control:
        handle = ctypes.c_void_p(self._window_handle())

        with (self._cache_request() as request,
            self._automation.get_object(ELEMENT_FROM_HANDLE_BUILD_CACHE, "ElementFromHandleBuildCache",
                "IUIAutomationElement", (ctypes.c_void_p, handle), (ctypes.c_void_p, request.pointer)) as window):
            return self._control(window, self._role(window, self._control_type(window)))

    # A request that fetches the read properties of the element and of every element below it in the raw view.
    def _cache_request(self) -> ComObject:
        request = self._automation.get_object(CREATE_CACHE_REQUEST, "CreateCacheRequest", "IUIAutomationCacheRequest")

        with self._automation.get_object(RAW_VIEW_CONDITION, "get_RawViewCondition",
            "IUIAutomationCondition") as raw_view:
            request.call(PUT_TREE_FILTER, "put_TreeFilter", (ctypes.c_void_p, raw_view.pointer))

        request.call(PUT_TREE_SCOPE, "put_TreeScope", (ctypes.c_int, SUBTREE))

        for property_id in CACHED_PROPERTIES:
            request.call(ADD_PROPERTY, "AddProperty", (ctypes.c_int, property_id))

        return request

    # The control of the element of the role, with the controls of the elements below it.
    def _control(self, element: ComObject, role: Role) -> Control:
        text_box = role is Role.TEXT_BOX
        caret = self._caret(element) if text_box and self._flag(element, TEXT_PATTERN_AVAILABLE_PROPERTY) else None
        bounds = element.get_value(CACHED_BOUNDING_RECTANGLE, "get_CachedBoundingRectangle", wintypes.RECT)
        return Control(role,
            self._name(element),
            Rectangle(bounds.left, bounds.top, bounds.right - bounds.left, bounds.bottom - bounds.top),
            self._property(element, VALUE_PROPERTY).take_text() if text_box else "",
            caret,
            element.get_value(CACHED_HAS_KEYBOARD_FOCUS, "get_CachedHasKeyboardFocus", wintypes.BOOL).value != 0,
            self._flag(element, IS_SELECTED_PROPERTY),
            self._children(element))

    # The role of the element of the control type.
    def _role(self, element: ComObject, control_type: int) -> Role:
        role = ROLES.get(control_type, Role.OTHER)

        if role is Role.DOCUMENT and (self._flag(element, IS_OFFSCREEN_PROPERTY) or not self._name(element)):
            return Role.OTHER

        return role

    # The cached name of the element.
    def _name(self, element: ComObject) -> str:
        return com.take_text(element.get_value(CACHED_NAME, "get_CachedName", ctypes.c_void_p).value)

    # The controls of the elements right below the element, without the system's title bar.
    def _children(self, element: ComObject) -> tuple[Control, ...]:
        children = element.get_optional_object(GET_CACHED_CHILDREN, "GetCachedChildren", "IUIAutomationElementArray")

        if children is None:
            return ()

        with children:
            count = children.get_value(ARRAY_LENGTH, "get_Length", ctypes.c_int).value
            return tuple(control for index in range(count) if (control := self._child(children, index)) is not None)

    # The control of the element at the index of the array, None for the system's title bar.
    def _child(self, children: ComObject, index: int) -> Control | None:
        with children.get_object(ARRAY_ELEMENT, "GetElement", "IUIAutomationElement", (ctypes.c_int, index)) as child:
            control_type = self._control_type(child)
            return None if control_type == TITLE_BAR else self._control(child, self._role(child, control_type))

    # The cached UI Automation control type of the element.
    def _control_type(self, element: ComObject) -> int:
        return element.get_value(CACHED_CONTROL_TYPE, "get_CachedControlType", ctypes.c_int).value

    # The cached value of the property of the element.
    def _property(self, element: ComObject, property_id: int) -> Variant:
        return element.get_value(GET_CACHED_PROPERTY_VALUE, "GetCachedPropertyValue", Variant,
            (ctypes.c_int, property_id))

    # The cached true or false of the property of the element, false when the element does not support it.
    def _flag(self, element: ComObject, property_id: int) -> bool:
        return self._property(element, property_id).take_flag()

    # The caret's place in the element's text: the length of the text before the end of the first selected range,
    # which is empty where only the caret is. None when the element reports no selected range. Fails with a
    # ControlLeftError when the element, which had a text pattern when the tree was read, gives none now.
    def _caret(self, element: ComObject) -> int | None:
        interface = ctypes.byref(com.guid(TEXT_PATTERN_INTERFACE))
        pattern = element.get_optional_object(GET_CURRENT_PATTERN_AS, "GetCurrentPatternAs", "IUIAutomationTextPattern",
            (ctypes.c_int, TEXT_PATTERN), (ctypes.c_void_p, interface))

        if pattern is None:
            raise ControlLeftError("the text box left the window while it was read")

        with (pattern as text,
            text.get_object(GET_SELECTION, "GetSelection", "IUIAutomationTextRangeArray") as selection,
            text.get_object(DOCUMENT_RANGE, "get_DocumentRange", "IUIAutomationTextRange") as before_caret):
            if selection.get_value(ARRAY_LENGTH, "get_Length", ctypes.c_int).value == 0:
                return None

            with selection.get_object(ARRAY_ELEMENT, "GetElement", "IUIAutomationTextRange",
                (ctypes.c_int, 0)) as selected:
                before_caret.call(MOVE_ENDPOINT_BY_RANGE, "MoveEndpointByRange", (ctypes.c_int, RANGE_END),
                    (ctypes.c_void_p, selected.pointer), (ctypes.c_int, RANGE_END))

            text_before = before_caret.get_value(GET_TEXT, "GetText", ctypes.c_void_p, (ctypes.c_int, WHOLE_TEXT))
            return len(com.take_text(text_before.value))
