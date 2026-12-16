import ctypes

from windows import com

TEXT = 8
FLAG = 11


# A value UI Automation reports, laid out as the system's VARIANT structure. Each take method reads the value and then
# frees what the structure holds.
class Variant(ctypes.Structure):
    # The value of each kind, as wide as the largest.
    class Value(ctypes.Union):
        _fields_ = [("pointer", ctypes.c_void_p), ("flag", ctypes.c_short), ("record", ctypes.c_void_p * 2)]

    _fields_ = [("kind", ctypes.c_ushort), ("reserved1", ctypes.c_ushort), ("reserved2", ctypes.c_ushort),
        ("reserved3", ctypes.c_ushort), ("value", Value)]

    # The text the variant holds, empty when it holds none, as for a property the element does not support.
    def take_text(self) -> str:
        try:
            return com.read_text(self.value.pointer or 0) if self.kind == TEXT else ""
        finally:
            com.clear_variant(ctypes.byref(self))

    # The true or false the variant holds, false when it holds none, as for a property the element does not support.
    def take_flag(self) -> bool:
        try:
            return self.kind == FLAG and self.value.flag != 0
        finally:
            com.clear_variant(ctypes.byref(self))
