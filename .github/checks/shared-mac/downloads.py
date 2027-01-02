# The downloads of the compiled crates and of the app of the base commit, which run while the tests of a head begin.
import os
import subprocess
import time
from pathlib import Path

import folders
from checks import BASE_APP, CHECKS_FOLDER, DOWNLOADS_END
from github_hub import DOWNLOAD_SECONDS
from handover import add_outputs
from mark import Mark
from process_group import end_group
from stopped import Stopped

SCRIPT = CHECKS_FOLDER / "shared-mac/downloads.sh"
POLL_SECONDS = 0.2


# The path of the file that downloads.sh makes at its end, which the tests find in the variable DOWNLOADS_END.
def end_path() -> Path:
    return folders.TEMP / DOWNLOADS_END


# One run of downloads.sh in the checkout of the head, which makes the file at end_path at its end.
class Downloads:
    # Starts the downloads in a process group of their own. Their outputs go to a file first.
    def __init__(self) -> None:
        self._outputs = folders.TEMP / "downloads-outputs.txt"
        self._outputs.touch()
        self._ends = time.monotonic() + DOWNLOAD_SECONDS
        self._process = subprocess.Popen(["bash", str(SCRIPT), str(folders.CRATES), BASE_APP,
            str(end_path())], cwd=folders.CHECKOUT,
            env={**os.environ, "GITHUB_OUTPUT": str(self._outputs)}, start_new_session=True)

    # Raises Stopped when the downloads run longer than DOWNLOAD_SECONDS, so that the head is tested again.
    def check_time(self) -> None:
        if self._process.poll() is None and time.monotonic() > self._ends:
            raise Stopped(Mark.LOST, f"The downloads did not end within {DOWNLOAD_SECONDS:g} seconds")

    # Waits for the end of the downloads. Raises Stopped as check_time does.
    def wait(self) -> None:
        while self._process.poll() is None:
            self.check_time()
            time.sleep(POLL_SECONDS)

    # Sets the outputs of downloads that came to their end. Kills the others with every process that they started, and
    # sets none of their outputs, so that no later step uploads or packs what they left. Removes the crates of Cargo
    # then, because the next head would take one that was unpacked in part for a whole one.
    def end(self) -> None:
        if self._process.poll() == 0:
            add_outputs(self._outputs)
        else:
            end_group(self._process)
            subprocess.run(["rm", "-rf", str(folders.REGISTRY)], check=True)
            print("The downloads were broken off, so their outputs are not set and the crates of Cargo are removed.",
                flush=True)
