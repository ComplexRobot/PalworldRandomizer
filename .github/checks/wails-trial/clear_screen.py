import ctypes
import subprocess
import sys
import time


# Minimizes every window on Windows, where a window of the runner's own otherwise covers those of the later starts,
# which the system opens behind it.
def clear_screen():
    if sys.platform == "win32":
        subprocess.run(["powershell", "-NoProfile", "-Command", "(New-Object -ComObject Shell.Application).MinimizeAll()"],
            check=True)
        # Lets a process that no input started bring its window to the front, by no wait after the last input.
        ctypes.windll.user32.keybd_event(0x12, 0, 0, 0)
        ctypes.windll.user32.keybd_event(0x12, 0, 2, 0)
        ctypes.windll.user32.SystemParametersInfoW(0x2001, 0, None, 2)
        time.sleep(1)
