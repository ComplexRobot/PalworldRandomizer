import contextlib

import psutil

# How much of the arguments of a process its text holds. The type of a process of Chrome is the first of them.
ARGUMENTS_LENGTH = 100


# Ends each process, also one that ends before that by itself, waits for at most the seconds until all are gone, and
# returns those that still run.
def end_processes(processes: list[psutil.Process], limit_seconds: float) -> list[psutil.Process]:
    for process in processes:
        with contextlib.suppress(psutil.NoSuchProcess):
            process.kill()

    _, running = psutil.wait_procs(processes, timeout=limit_seconds)
    return running


# The process of the id in words: its name, its id and the start of its arguments.
def process_text(process_id: int) -> str:
    try:
        process = psutil.Process(process_id)
        arguments = " ".join(process.cmdline()[1:])[:ARGUMENTS_LENGTH]
        return f"{process.name()} ({process_id}) {arguments}".strip()
    except psutil.Error as error:
        return f"the process {process_id}, of which the system tells no more: {error}"
