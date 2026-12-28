import ctypes
from ctypes import wintypes
from pathlib import Path

from driver.c_calls import declare
from driver.driver_error import DriverError

_restart_manager = ctypes.WinDLL("rstrtmgr")

KEY_LENGTH = 32
APP_NAME_LENGTH = 255
SERVICE_NAME_LENGTH = 63
MORE_DATA = 234


# The system's RM_UNIQUE_PROCESS structure, which names a process.
class _UniqueProcess(ctypes.Structure):
    _fields_ = [("dwProcessId", wintypes.DWORD), ("ProcessStartTime", wintypes.FILETIME)]


# The system's RM_PROCESS_INFO structure, which describes a process that uses a file.
class _ProcessInfo(ctypes.Structure):
    _fields_ = [("Process", _UniqueProcess), ("strAppName", wintypes.WCHAR * (APP_NAME_LENGTH + 1)),
        ("strServiceShortName", wintypes.WCHAR * (SERVICE_NAME_LENGTH + 1)), ("ApplicationType", ctypes.c_int),
        ("AppStatus", wintypes.ULONG), ("TSSessionId", wintypes.DWORD), ("bRestartable", wintypes.BOOL)]


_start_session = declare(_restart_manager.RmStartSession, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD,
    wintypes.LPWSTR)
_register_resources = declare(_restart_manager.RmRegisterResources, wintypes.DWORD, wintypes.DWORD, wintypes.UINT,
    ctypes.c_void_p, wintypes.UINT, ctypes.c_void_p, wintypes.UINT, ctypes.c_void_p)
_get_list = declare(_restart_manager.RmGetList, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p, ctypes.c_void_p,
    ctypes.c_void_p, ctypes.c_void_p)
_end_session = declare(_restart_manager.RmEndSession, wintypes.DWORD, wintypes.DWORD)


# The ids of the processes that have the file open, from the Restart Manager, with which an installer finds the programs
# that it has to close.
def file_holders(path: Path) -> tuple[int, ...]:
    session = wintypes.DWORD()
    _require("RmStartSession", _start_session(ctypes.byref(session), 0, ctypes.create_unicode_buffer(KEY_LENGTH + 1)))

    try:
        files = (wintypes.LPCWSTR * 1)(str(path))
        _require("RmRegisterResources", _register_resources(session, len(files), files, 0, None, 0, None))
        return _listed_processes(session)
    finally:
        _end_session(session)


# The ids of the processes that use the files of the session. Asks again with more room while the list has grown.
def _listed_processes(session: wintypes.DWORD) -> tuple[int, ...]:
    needed = wintypes.UINT(1)
    result = MORE_DATA

    while result == MORE_DATA:
        processes = (_ProcessInfo * needed.value)()
        count = wintypes.UINT(len(processes))
        result = _get_list(session, ctypes.byref(needed), ctypes.byref(count), processes,
            ctypes.byref(wintypes.DWORD()))

    _require("RmGetList", result)
    return tuple(process.Process.dwProcessId for process in processes[:count.value])


# Fails when the call returned an error.
def _require(call: str, error: int) -> None:
    if error:
        raise DriverError(f"{call} failed: {ctypes.FormatError(error).strip()}")
