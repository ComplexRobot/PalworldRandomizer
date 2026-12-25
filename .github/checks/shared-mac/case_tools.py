# What the cases that start processes share.
import time

import processes


# Whether a process of this user runs with the command, a second after a kill took effect.
def runs(command: str) -> bool:
    time.sleep(1)
    return any(processes.command(process) == command for process in processes.running())