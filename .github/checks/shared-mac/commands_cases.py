# The cases of the new tries after a command failed.
import subprocess
import unittest
from unittest import mock

import commands
from github_hub import is_refusal


# What a command gives after one or more failures.
class CommandCases(unittest.TestCase):
    # Runs a command that fails with each of the texts in turn and then prints done, and returns what that printed and
    # the number of the tries.
    def tries(self, *failures: str) -> tuple[str, int]:
        answers = [subprocess.CalledProcessError(1, "gh", "", text) for text in failures]

        with (mock.patch.object(subprocess, "run", side_effect=[*answers, mock.Mock(stdout="done")]) as run,
            mock.patch.object(commands.time, "sleep")):
            try:
                return commands.run(["gh"], 1, is_refusal), run.call_count
            except subprocess.CalledProcessError:
                return "refused", run.call_count

    # A fault of the network and a rate limit get another try, and a refusal gets none.
    def test_faults_and_rate_limits_are_tried_again_and_refusals_are_not(self) -> None:
        self.assertEqual(("done", 3), self.tries("error connecting to api.github.com", "HTTP 502"))
        self.assertEqual(("done", 2), self.tries("API rate limit exceeded (HTTP 403)"))
        self.assertEqual(("refused", 1), self.tries("Validation Failed (HTTP 422)"))


if __name__ == "__main__":
    unittest.main()