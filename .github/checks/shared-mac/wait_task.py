# Usage: python3 -B wait_task.py, in a job with a Mac, with the variables of GitHub Actions in the environment.
# Waits until serve_mac.py hands this Mac the next head, writes it to TASK for the next steps and sets the outputs name,
# which no other test has, log, the path of the log file, and pictures, the folder with the picture of the screen. Sets
# SHARED_MAC_DONE for the rest of the job when no head is left. Fails after WAIT_MINUTES without either, because the
# Linux side then never started or died.
import subprocess
import sys
import time

import context
from github_hub import GitHubHub
from task import Task, end_of, next_task

POLL_SECONDS = 10


# Nothing came within the time.
class NoTask(Exception):
    pass


# The next task of the job after the one with the name in done, or None when no head is left. Raises NoTask after the
# seconds without either.
def wait(hub: GitHubHub, job: tuple[int, int], done: str, seconds: float) -> Task | None:
    limit = time.monotonic() + seconds

    while time.monotonic() < limit:
        try:
            logs = hub.logs()
        except subprocess.SubprocessError as failure:
            print(f"::warning::The logs could not be read: {failure}", flush=True)
            logs = {}

        task = next_task(logs, job, done)

        if task is not None or end_of(job) in logs:
            return task

        time.sleep(POLL_SECONDS)

    raise NoTask


# Waits for the task and hands it to the later steps.
def main() -> None:
    tested = Task.load(context.TASK).name if context.TASK.exists() else ""

    try:
        task = wait(context.hub(), context.job(), tested, context.WAIT_MINUTES * 60)
    except NoTask:
        sys.exit(f"::error::No task came within {context.WAIT_MINUTES} minutes. The job ends, so that the Mac is free.")

    if task is None:
        print("No head waits for this Mac, or no time is left for a test. The job ends.")
        context.hand_over("GITHUB_ENV", "SHARED_MAC_DONE", "yes")
        return

    task.save(context.TASK)
    context.hand_over("GITHUB_OUTPUT", "name", task.name)
    context.hand_over("GITHUB_OUTPUT", "log", context.FOLDER / task.log_name)
    context.hand_over("GITHUB_OUTPUT", "pictures", context.TEMP / "desktop-start")
    print(f"This Mac tests #{task.entry.number} at {task.head}.")


if __name__ == "__main__":
    main()