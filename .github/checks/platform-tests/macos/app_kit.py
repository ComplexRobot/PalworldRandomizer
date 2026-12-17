import ctypes
from ctypes import c_char_p, c_double, c_ulong, c_void_p

from driver.driver_error import DriverError
from driver.rectangle import Rectangle
from macos.c_calls import declare

OBJECTIVE_C_PATH = "/usr/lib/libobjc.A.dylib"
APP_KIT_PATH = "/System/Library/Frameworks/AppKit.framework/AppKit"


# Reads from AppKit what the system sets for every app: the main screen's area that the menu bar and the Dock leave
# to windows, which a window fills when the system zooms it, and the longest time between two clicks of a
# double-click.
class AppKit:
    # A rectangle as AppKit reports it, measured from the bottom left corner of the main screen.
    class _Rect(ctypes.Structure):
        _fields_ = [("x", c_double), ("y", c_double), ("width", c_double), ("height", c_double)]

    # Loads the Objective-C runtime and AppKit and declares the messages.
    def __init__(self) -> None:
        runtime = ctypes.CDLL(OBJECTIVE_C_PATH)
        ctypes.CDLL(APP_KIT_PATH)
        declare(runtime.objc_getClass, c_void_p, c_char_p)
        declare(runtime.sel_registerName, c_void_p, c_char_p)
        self._runtime = runtime
        send = ctypes.cast(runtime.objc_msgSend, c_void_p).value
        self._send_object = ctypes.CFUNCTYPE(c_void_p, c_void_p, c_void_p)(send)
        self._send_index = ctypes.CFUNCTYPE(c_void_p, c_void_p, c_void_p, c_ulong)(send)
        self._send_count = ctypes.CFUNCTYPE(c_ulong, c_void_p, c_void_p)(send)
        self._send_number = ctypes.CFUNCTYPE(c_double, c_void_p, c_void_p)(send)
        self._send_rectangle = ctypes.CFUNCTYPE(AppKit._Rect, c_void_p, c_void_p)(send)

    # The area of the main screen, the one with the menu bar, that windows may fill, in the coordinates of input
    # events, measured from the top left corner of that screen.
    def visible_area(self) -> Rectangle:
        screens = self._send_object(self._class("NSScreen"), self._selector("screens"))

        if not screens or not self._send_count(screens, self._selector("count")):
            raise DriverError("AppKit lists no screen")

        main = self._send_index(screens, self._selector("objectAtIndex:"), 0)
        frame = self._send_rectangle(main, self._selector("frame"))
        visible = self._send_rectangle(main, self._selector("visibleFrame"))
        return Rectangle(visible.x, frame.height - visible.y - visible.height, visible.width, visible.height)

    # The longest time in seconds between two clicks that the system counts as a double-click.
    def double_click_seconds(self) -> float:
        return self._send_number(self._class("NSEvent"), self._selector("doubleClickInterval"))

    # The class with the name.
    def _class(self, name: str) -> int:
        return self._runtime.objc_getClass(name.encode("ascii"))

    # The selector with the name.
    def _selector(self, name: str) -> int:
        return self._runtime.sel_registerName(name.encode("ascii"))
