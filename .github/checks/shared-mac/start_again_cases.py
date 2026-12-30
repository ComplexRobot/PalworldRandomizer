# The cases of the job of share-macs.yml that starts the coordinator again after a run that did not end well. A stand-in
# for gh takes the starts.
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

import yaml

from checks import CHECKS_FOLDER, ENCODING

WORKFLOW = CHECKS_FOLDER.parent / "workflows/share-macs.yml"

# Refuses the first starts, as many as the file refusals has lines, and notes each start in the file starts.
GH = """#!/bin/bash
echo "$*" >> starts
[ "$(wc -l < starts)" -gt "$(wc -l < refusals)" ]
"""


# The job that starts the next coordinator.
class StartAgainCases(unittest.TestCase):
    # Reads the job and its one step.
    def setUp(self) -> None:
        workflow = yaml.safe_load(WORKFLOW.read_text(encoding=ENCODING))
        self.job = workflow["jobs"]["start-again"]
        [self.step] = self.job["steps"]

    # Runs the script of the step without its pause, with GitHub refusing the first starts, and returns the starts.
    def start(self, refusals: int = 0) -> list[str]:
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            (folder / "gh").write_text(GH)
            (folder / "gh").chmod(0o755)
            (folder / "refusals").write_text("refused\n" * refusals)
            subprocess.run(["bash", "-e", "-c", self.step["run"]], cwd=folder, check=True, timeout=60,
                env={"PATH": f"{folder}:{os.environ['PATH']}", "PAUSE": "0", "BRANCH": "main",
                "GITHUB_REPOSITORY": "owner/repo"})
            return (folder / "starts").read_text().splitlines()

    # Ten coordinators in a row fail, and each one starts the next. No start and no condition counts them.
    def test_a_coordinator_follows_however_many_failed(self) -> None:
        for _ in range(10):
            self.assertEqual(["workflow run share-macs.yml -R owner/repo -r main"], self.start())

        self.assertEqual("${{ !cancelled() && needs.share.result != 'success' }}", self.job["if"])

    # GitHub refuses the start ten times, and the script tries on until GitHub takes it.
    def test_a_refused_start_is_tried_again(self) -> None:
        self.assertEqual(11, len(self.start(refusals=10)))

    # The script waits before each start.
    def test_a_pause_comes_before_each_start(self) -> None:
        self.assertGreaterEqual(int(self.step["env"]["PAUSE"]), 60)
        self.assertTrue(self.step["run"].startswith('until sleep "$PAUSE" && gh workflow run '))


if __name__ == "__main__":
    unittest.main()