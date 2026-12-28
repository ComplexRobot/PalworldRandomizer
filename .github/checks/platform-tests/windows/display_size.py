import ctypes
from ctypes import wintypes

from driver.driver_error import DriverError

_user32 = ctypes.WinDLL("user32")

# The number of the mode that the display has now, in the place of that of one that it could have.
CURRENT_MODE = 0xFFFFFFFF

# The bits which say that a mode gives a width and a height.
SIZE_FIELDS = 0x80000 | 0x100000


# The system's DEVMODEW structure, of which only the size of the display is read and set.
class _Mode(ctypes.Structure):
    _fields_ = [("name", wintypes.WCHAR * 32), ("versions", wintypes.WORD * 2), ("size", wintypes.WORD),
        ("extra", wintypes.WORD), ("fields", wintypes.DWORD), ("others", ctypes.c_byte * 96),
        ("width", wintypes.DWORD), ("height", wintypes.DWORD), ("rest", wintypes.DWORD * 10)]


# Gives the main display the width and height in pixels until the user signs out, and returns those before.
def set_display_size(size: tuple[int, int]) -> tuple[int, int]:
    before = _Mode(size=ctypes.sizeof(_Mode))

    if not _user32.EnumDisplaySettingsW(None, wintypes.DWORD(CURRENT_MODE), ctypes.byref(before)):
        raise DriverError("EnumDisplaySettingsW gave no mode of the display")

    width, height = size
    mode = _Mode(size=ctypes.sizeof(_Mode), fields=SIZE_FIELDS, width=width, height=height)
    result = _user32.ChangeDisplaySettingsExW(None, ctypes.byref(mode), None, 0, None)

    if result != 0:
        raise DriverError(f"ChangeDisplaySettingsExW refused {width} x {height} pixels with {result}")

    return before.width, before.height
