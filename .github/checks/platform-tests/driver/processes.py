import contextlib

import psutil


# Ends each process, also one that ends before that by itself, waits for at most the seconds until all are gone, and
# returns those that still run.
def end_processes(processes: list[psutil.Process], limit_seconds: float) -> list[psutil.Process]:
    for process in processes:
        with contextlib.suppress(psutil.NoSuchProcess):
            process.kill()

    _, running = psutil.wait_procs(processes, timeout=limit_seconds)
    return running
