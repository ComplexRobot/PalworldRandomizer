# Tests that every case passes on the simulated app without a fault, on each system and in each browser. A pass here
# shows that a case takes the right behavior, and is no result of a live target.
import unittest

from case_fakes.profiles import PROFILES
from case_fakes.simulated_target import SimulatedTarget
from cases.catalog import cases_for


# The cases on the simulated app without faults.
class CasesOnTheSimulatedAppTests(unittest.TestCase):
    # Each case of each target passes, prints nothing and leaves the app stopped with no input held.
    def test_every_case_passes_on_the_right_behavior(self) -> None:
        for profile in PROFILES:
            for case in SimulatedTarget(profile).cases():
                with self.subTest(target=profile.name, case=case.name):
                    simulated = SimulatedTarget(profile)

                    simulated.run_case(case.name)

                    self.assertEqual("", simulated.output.getvalue())
                    self.assertFalse(simulated.app.is_running())

    # The runner runs every case of the target and reports each pass, and exits with 0.
    def test_the_runner_passes_every_case_and_exits_with_0(self) -> None:
        for profile in PROFILES:
            with self.subTest(profile.name):
                simulated = SimulatedTarget(profile)

                exit_code = simulated.runner().run()

                lines = simulated.output.getvalue().splitlines()
                count = len(cases_for(profile))
                self.assertEqual(0, exit_code)
                self.assertEqual(f"{count} cases on {profile.name}.", lines[0])
                self.assertEqual(f"{count} of {count} cases passed on {profile.name}.", lines[-1])
                self.assertEqual(count, sum(line.startswith("PASS ") for line in lines))
