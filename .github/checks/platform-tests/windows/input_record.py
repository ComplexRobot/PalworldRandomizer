import ctypes
from ctypes import wintypes
from typing import Self

INPUT_MOUSE = 0
INPUT_KEYBOARD = 1


# One mouse or keyboard event for SendInput, laid out as the system's INPUT structure.
class InputRecord(ctypes.Structure):
    # The system's MOUSEINPUT structure.
    class Mouse(ctypes.Structure):
        _fields_ = [("dx", wintypes.LONG), ("dy", wintypes.LONG), ("mouseData", wintypes.DWORD),
            ("dwFlags", wintypes.DWORD), ("time", wintypes.DWORD), ("dwExtraInfo", ctypes.c_size_t)]

    # The system's KEYBDINPUT structure.
    class Keyboard(ctypes.Structure):
        _fields_ = [("wVk", wintypes.WORD), ("wScan", wintypes.WORD), ("dwFlags", wintypes.DWORD),
            ("time", wintypes.DWORD), ("dwExtraInfo", ctypes.c_size_t)]

    # The event of either kind.
    class Event(ctypes.Union):
        pass

    Event._fields_ = [("mouse", Mouse), ("keyboard", Keyboard)]
    _fields_ = [("type", wintypes.DWORD), ("event", Event)]

    # A mouse event with the flags, at the place for an absolute move, or with the turn of the wheel.
    @classmethod
    def mouse(cls, flags: int, left: int = 0, top: int = 0, turn: int = 0) -> Self:
        record = cls(type=INPUT_MOUSE)
        record.event.mouse = cls.Mouse(dx=left, dy=top, mouseData=turn, dwFlags=flags)
        return record

    # A keyboard event of the virtual key and scan code with the flags.
    @classmethod
    def keyboard(cls, virtual_key: int, scan_code: int, flags: int) -> Self:
        record = cls(type=INPUT_KEYBOARD)
        record.event.keyboard = cls.Keyboard(wVk=virtual_key, wScan=scan_code, dwFlags=flags)
        return record
