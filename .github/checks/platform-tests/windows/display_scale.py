import ctypes
from ctypes import wintypes

from driver.driver_error import DriverError

_user32 = ctypes.WinDLL("user32")

ACTIVE_PATHS = 2

# The kinds of packet through which the settings of Windows read and set the scale of a display. Microsoft does not
# document them.
READ_SCALE = -3
SET_SCALE = -4

# The step from the scale that Windows recommends on the hosted machines, 100 percent, to the next one, and that scale.
NEXT_SCALE_STEP = 1
NEXT_SCALE = 1.25

# The step to 150 percent, which Windows offers only on a larger display than the first one of the hosted machines.
LARGE_SCALE_STEP = 2


# The system's DISPLAYCONFIG_PATH_INFO structure, of which only the display adapter and its source are read.
class _Path(ctypes.Structure):
    _fields_ = [("adapter", wintypes.UINT * 2), ("source", wintypes.UINT), ("rest", wintypes.UINT * 15)]


# The system's DISPLAYCONFIG_MODE_INFO structure, of which nothing is read.
class _Mode(ctypes.Structure):
    _fields_ = [("content", ctypes.c_uint64 * 8)]


# The start of each packet, the system's DISPLAYCONFIG_DEVICE_INFO_HEADER structure.
class _Header(ctypes.Structure):
    _fields_ = [("kind", ctypes.c_int), ("size", wintypes.UINT), ("adapter", wintypes.UINT * 2),
        ("source", wintypes.UINT)]


# The packet that reads the scale, in steps from the one that Windows recommends.
class _ReadScale(ctypes.Structure):
    _fields_ = [("header", _Header), ("least", ctypes.c_int), ("current", ctypes.c_int), ("most", ctypes.c_int)]


# The packet that sets the scale.
class _SetScale(ctypes.Structure):
    _fields_ = [("header", _Header), ("step", ctypes.c_int)]


# Sets the scale of the main display, in steps from the one that Windows recommends, and returns the step before. The
# steps lead through 100, 125, 150 and 175 percent.
def set_display_scale(step: int) -> int:
    path = _main_path()
    scale = _ReadScale()
    scale.header = _Header(READ_SCALE, ctypes.sizeof(_ReadScale), path.adapter, path.source)
    _require(_user32.DisplayConfigGetDeviceInfo(ctypes.byref(scale)), "DisplayConfigGetDeviceInfo")

    if not scale.least <= step <= scale.most:
        raise DriverError(f"the display takes the scales {scale.least} to {scale.most}, not {step}")

    change = _SetScale(_Header(SET_SCALE, ctypes.sizeof(_SetScale), path.adapter, path.source), step)
    _require(_user32.DisplayConfigSetDeviceInfo(ctypes.byref(change)), "DisplayConfigSetDeviceInfo")
    return scale.current


# The path of the first active display.
def _main_path() -> _Path:
    path_count, mode_count = wintypes.UINT(), wintypes.UINT()
    _require(_user32.GetDisplayConfigBufferSizes(ACTIVE_PATHS, ctypes.byref(path_count), ctypes.byref(mode_count)),
        "GetDisplayConfigBufferSizes")
    paths = (_Path * path_count.value)()
    modes = (_Mode * mode_count.value)()
    _require(_user32.QueryDisplayConfig(ACTIVE_PATHS, ctypes.byref(path_count), paths, ctypes.byref(mode_count),
        modes, None), "QueryDisplayConfig")
    return paths[0]


# Fails when the result of the call is an error of the system.
def _require(result: int, call: str) -> None:
    if result != 0:
        raise DriverError(f"{call} failed: {ctypes.FormatError(result).strip()}")
