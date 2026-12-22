import subprocess
import sys
import time


# Minimizes every window on Windows, where a window of the runner's own otherwise covers those of the later starts,
# which the system opens behind it.
def clear_screen():
    if sys.platform == "win32":
        subprocess.run(["powershell", "-NoProfile", "-Command", "(New-Object -ComObject Shell.Application).MinimizeAll()"],
            check=True)
        time.sleep(1)
