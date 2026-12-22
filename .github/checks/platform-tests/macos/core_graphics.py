import ctypes
from ctypes import c_bool, c_double, c_int32, c_int64, c_uint16, c_uint32, c_uint64, c_ulong, c_void_p

from driver.permission_refused import PermissionRefused
from driver.point import Point
from macos.c_calls import declare
from macos.core_foundation import CoreFoundation

PATH = "/System/Library/Frameworks/CoreGraphics.framework/CoreGraphics"
POST_PERMISSION = "Accessibility (posting input events)"
HID_EVENT_TAP = 0
CLICK_STATE_FIELD = 1
ON_SCREEN_ONLY = 1
EXCLUDE_DESKTOP_ELEMENTS = 16
NULL_WINDOW = 0
COMBINED_SESSION_STATE = 0
# The keys of a window's dictionary that hold the id and the name of the process that owns the window.
OWNER_ID = "kCGWindowOwnerPID"
OWNER_NAME = "kCGWindowOwnerName"
# The bits of an event's flags that say which modifier keys are down, by side and in all; the event's other bits stay.
MODIFIER_FLAGS = 0x00FF20FF


# The Quartz calls the driver needs: posting mouse and key events into the system's input path, where the pointer is,
# the list of windows on the screen and the permission checks.
class CoreGraphics:
    # A point in the coordinates of Quartz events, measured from the top left corner of the main screen.
    class _Point(ctypes.Structure):
        _fields_ = [("x", c_double), ("y", c_double)]

    # Loads the framework and declares the calls.
    def __init__(self, core: CoreFoundation) -> None:
        library = ctypes.CDLL(PATH)
        self._library = library
        self._core = core
        declare(library.CGPreflightPostEventAccess, c_bool)
        declare(library.CGPreflightListenEventAccess, c_bool)
        declare(library.CGPreflightScreenCaptureAccess, c_bool)
        declare(library.CGEventCreate, c_void_p, c_void_p)
        declare(library.CGEventGetLocation, CoreGraphics._Point, c_void_p)
        declare(library.CGEventCreateMouseEvent, c_void_p, c_void_p, c_uint32, CoreGraphics._Point, c_uint32)
        declare(library.CGEventCreateKeyboardEvent, c_void_p, c_void_p, c_uint16, c_bool)
        declare(library.CGEventSetType, None, c_void_p, c_uint32)
        declare(library.CGEventGetFlags, c_uint64, c_void_p)
        declare(library.CGEventSetFlags, None, c_void_p, c_uint64)
        declare(library.CGEventSetIntegerValueField, None, c_void_p, c_uint32, c_int64)
        declare(library.CGEventKeyboardSetUnicodeString, None, c_void_p, c_ulong, ctypes.POINTER(c_uint16))
        declare(library.CGEventPost, None, c_uint32, c_void_p)
        declare(library.CGWindowListCopyWindowInfo, c_void_p, c_uint32, c_uint32)
        declare(library.CGEventSourceButtonState, c_bool, c_int32, c_uint32)
        declare(library.CGEventSourceKeyState, c_bool, c_int32, c_uint16)
        declare(library.CGEventSourceFlagsState, c_uint64, c_int32)

    # Whether the system lets this process post input events, listen to them and capture the screen, by the name of
    # each permission.
    def permissions(self) -> dict[str, bool]:
        return {
            POST_PERMISSION: self.may_post(),
            "Input Monitoring (listening to input events)": bool(self._library.CGPreflightListenEventAccess()),
            "Screen Recording": bool(self._library.CGPreflightScreenCaptureAccess()),
        }

    # Whether the system lets this process post input events.
    def may_post(self) -> bool:
        return bool(self._library.CGPreflightPostEventAccess())

    # Where the pointer is now.
    def pointer(self) -> Point:
        event = self._library.CGEventCreate(None)

        try:
            location = self._library.CGEventGetLocation(event)
        finally:
            self._core.release(event)

        return Point(location.x, location.y)

    # Whether the session's input state, which posted events change too, has the mouse button with the number down.
    def button_down(self, number: int) -> bool:
        return bool(self._library.CGEventSourceButtonState(COMBINED_SESSION_STATE, number))

    # Whether the session's input state has the key with the code down.
    def key_down(self, code: int) -> bool:
        return bool(self._library.CGEventSourceKeyState(COMBINED_SESSION_STATE, code))

    # The modifier flags the session's input state holds.
    def modifier_flags(self) -> int:
        return self._library.CGEventSourceFlagsState(COMBINED_SESSION_STATE)

    # Posts a mouse event of the kind for the button at the point, as the click count-th click in a row, with the
    # modifier flags of the keys held.
    def post_mouse(self, kind: int, point: Point, button: int, click_count: int, flags: int) -> None:
        self._require_post()
        event = self._library.CGEventCreateMouseEvent(None, kind, CoreGraphics._Point(point.left, point.top), button)
        self._library.CGEventSetIntegerValueField(event, CLICK_STATE_FIELD, click_count)
        self._post(event, flags)

    # Posts a key event for the key code, of the kind when one is given, with the modifier flags, typing the text
    # when one is given.
    def post_key(self, code: int, down: bool, flags: int, kind: int | None = None, text: str = "") -> None:
        self._require_post()
        event = self._library.CGEventCreateKeyboardEvent(None, code, down)

        if kind is not None:
            self._library.CGEventSetType(event, kind)

        if text:
            units = text.encode("utf-16-le")
            count = len(units) // 2
            self._library.CGEventKeyboardSetUnicodeString(event, count, (c_uint16 * count).from_buffer_copy(units))

        self._post(event, flags)

    # The windows on the screen, front to back, each as the window server's dictionary of its properties.
    def windows_on_screen(self) -> list[dict[str, object]]:
        array = self._library.CGWindowListCopyWindowInfo(ON_SCREEN_ONLY | EXCLUDE_DESKTOP_ELEMENTS, NULL_WINDOW)

        try:
            windows = self._core.to_python(array)
        finally:
            self._core.release(array)

        return windows if isinstance(windows, list) else []

    # Sets the event's modifier flags to the flags, keeping its other flags, posts it into the system's input path and
    # releases it.
    def _post(self, event: int, flags: int) -> None:
        try:
            kept = self._library.CGEventGetFlags(event) & ~MODIFIER_FLAGS
            self._library.CGEventSetFlags(event, kept | flags)
            self._library.CGEventPost(HID_EVENT_TAP, event)
        finally:
            self._core.release(event)

    # Fails with PermissionRefused unless the system lets this process post input events, which it would drop.
    def _require_post(self) -> None:
        if not self.may_post():
            raise PermissionRefused(POST_PERMISSION)
