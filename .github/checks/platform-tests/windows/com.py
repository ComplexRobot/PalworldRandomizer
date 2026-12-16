import ctypes
import uuid

from driver.driver_error import DriverError

_ole32 = ctypes.WinDLL("ole32")
_oleaut32 = ctypes.WinDLL("oleaut32")

MULTITHREADED = 0
IN_PROCESS_SERVER = 1
GUID_BYTES = 16

_ole32.CoInitializeEx.restype = ctypes.c_long
_ole32.CoInitializeEx.argtypes = (ctypes.c_void_p, ctypes.c_uint)
_ole32.CoCreateInstance.restype = ctypes.c_long
_ole32.CoCreateInstance.argtypes = (ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint, ctypes.c_void_p,
    ctypes.c_void_p)
_oleaut32.SysStringLen.restype = ctypes.c_uint
_oleaut32.SysStringLen.argtypes = (ctypes.c_void_p,)
_oleaut32.SysFreeString.restype = None
_oleaut32.SysFreeString.argtypes = (ctypes.c_void_p,)
_oleaut32.VariantClear.restype = ctypes.c_long
_oleaut32.VariantClear.argtypes = (ctypes.c_void_p,)


# Raises DriverError when the result of the call is a failure.
def check(result: int, call: str) -> None:
    if result < 0:
        raise DriverError(f"{call} failed with HRESULT 0x{result & 0xFFFFFFFF:08X}")


# The GUID of the text, laid out as the system's GUID structure.
def guid(text: str) -> ctypes.Array:
    return (ctypes.c_ubyte * GUID_BYTES).from_buffer_copy(uuid.UUID(text).bytes_le)


# Lets this thread call COM objects from any thread.
def initialize() -> None:
    check(_ole32.CoInitializeEx(None, MULTITHREADED), "CoInitializeEx")


# The address of a new object of the class, with one reference to its interface.
def create_instance(class_id: str, interface_id: str) -> int:
    instance = ctypes.c_void_p()
    check(_ole32.CoCreateInstance(ctypes.byref(guid(class_id)), None, IN_PROCESS_SERVER,
        ctypes.byref(guid(interface_id)), ctypes.byref(instance)), "CoCreateInstance")
    return instance.value or 0


# The text of the system string at the address, which stays owned by its caller.
def read_text(address: int) -> str:
    return ctypes.wstring_at(address, _oleaut32.SysStringLen(address)) if address else ""


# The text of the system string at the address, which this frees.
def take_text(address: int | None) -> str:
    try:
        return read_text(address or 0)
    finally:
        _oleaut32.SysFreeString(address)


# Frees what the VARIANT structure at the address holds and empties it.
def clear_variant(address: ctypes.c_void_p) -> None:
    check(_oleaut32.VariantClear(address), "VariantClear")
