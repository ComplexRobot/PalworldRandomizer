# Usage: python3 -B take_head.py, in a job with a Mac, with GH_TOKEN, the variables of GitHub Actions and BASE, the
# branch whose pull requests share the Macs, in the environment.
# Takes the next head for this job, writes it to TASK for the next steps and sets the outputs number, name, which no
# other test has, log, the path of the log file, and pictures, the folder with the picture of the screen. Without a head
# it sets SHARED_MAC_DONE for the rest of the job.
import os

import context
from mac_job import MacJob

taken = MacJob(context.hub(os.environ["GH_TOKEN"]), context.job(), context.last_start()).take()

if taken is None:
    print("No head waits for this Mac, or no time is left for a test. The job ends.")

    with open(os.environ["GITHUB_ENV"], "a", encoding="utf-8") as variables:
        variables.write("SHARED_MAC_DONE=yes\n")
else:
    pull_request, place, below = taken
    context.RESULT.unlink(missing_ok=True)
    context.write(context.TASK, number=pull_request.number, head=pull_request.head, place=place,
        tests_run=pull_request.tests_run, below=[(lower.number, lower.head) for lower in below])
    name = f"macOS-{pull_request.number}-{pull_request.head[:8]}-{place}"
    context.set_output("number", pull_request.number)
    context.set_output("name", name)
    context.set_output("log", context.FOLDER / f"checks-{name}.txt")
    context.set_output("pictures", context.TEMP / "desktop-start")
    print(f"This Mac tests #{pull_request.number} at {pull_request.head}, whose other tests are "
        f"{pull_request.tests.name.lower()}.")
