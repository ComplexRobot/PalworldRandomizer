import ctypes
from ctypes import wintypes

ntdll = ctypes.WinDLL("ntdll")
advapi = ctypes.WinDLL("advapi32", use_last_error=True)
kernel = ctypes.WinDLL("kernel32", use_last_error=True)


def enable(name):
    token = wintypes.HANDLE()
    kernel.GetCurrentProcess.restype = wintypes.HANDLE
    assert advapi.OpenProcessToken(wintypes.HANDLE(kernel.GetCurrentProcess()), 0x28, ctypes.byref(token))
    luid = (wintypes.DWORD * 2)()
    assert advapi.LookupPrivilegeValueW(None, name, luid)
    privileges = (wintypes.DWORD * 4)(1, luid[0], luid[1], 2)
    advapi.AdjustTokenPrivileges(token, False, privileges, 0, None, None)
    print(name, ctypes.get_last_error())


def purge():
    for command in (2, 3, 4):
        value = ctypes.c_int(command)
        status = ntdll.NtSetSystemInformation(80, ctypes.byref(value), 4)
        if status:
            print(f"purge {command}: {status & 0xffffffff:#x}")


