import contextlib

import psutil

# Ends each process, also one that ends before that by itself, and waits for at most the seconds until all are gone.
def end_processes(processes: list[psutil.Process], limit_seconds: float) -> None:
    for process in processes:
        with contextlib.suppress(psutil.NoSuchProcess):
            process.kill()

    psutil.wait_procs(processes, timeout=limit_seconds)
