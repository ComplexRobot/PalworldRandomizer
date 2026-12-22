# Usage: python3 -B desktop_speed_cases.py
# Tests of what desktop_speed.py decides: on made-up times of both apps, and on a process that logs one of the two
# compared times and exits. Needs what desktop_speed.py needs.
import contextlib
import io
import sys
import unittest

import desktop_speed

SPLASH = "SplashShown"
UI = "UIShown"
WINDOWS = "win32"
SPLASH_AFTER = 360
UI_AFTER = 500
# How far each start of a round is from the times above, in milliseconds, for the base and for the app with the change.
# Neither app is faster than the other by them.
BASE_NOISE = [0, 12, -5, 8, -9, 3, 15, -2, 6, -11]
CHANGED_NOISE = [7, -8, 11, -3, 4, 14, -10, 1, -6, 9]
DELAY = 80


# The phases of the pairs of a round, in which the change delays the splash and the whole UI by the milliseconds.
def pairs(splash_delay=0, ui_delay=0):
    return [({SPLASH: SPLASH_AFTER + base, UI: UI_AFTER + base},
        {SPLASH: SPLASH_AFTER + changed + splash_delay, UI: UI_AFTER + changed + ui_delay})
        for base, changed in zip(BASE_NOISE, CHANGED_NOISE)]


# What the check decides on the rounds, given by their pairs in the order in which it measures them.
class DecisionTests(unittest.TestCase):
    # Compares and judges the rounds on the system. Returns the exit code, the printed output and the number of rounds
    # that the check measured.
    def _judge(self, *measured, system=WINDOWS):
        rounds = desktop_speed.compare_rounds(iter(measured).__next__)
        output = io.StringIO()
        exit_code = 0

        with contextlib.redirect_stdout(output):
            desktop_speed.print_table(rounds)

            try:
                desktop_speed.judge(rounds, system)
            except SystemExit as exited:
                exit_code = exited.code

        return exit_code, output.getvalue(), len(rounds)

    # Without a change of the times, one round passes.
    def test_no_change_passes_after_one_round(self):
        exit_code, _, rounds = self._judge(pairs())

        self.assertEqual((0, 1), (exit_code, rounds))

    # A faster app passes after one round.
    def test_a_faster_app_passes_after_one_round(self):
        exit_code, _, rounds = self._judge(pairs(-DELAY, -DELAY))

        self.assertEqual((0, 1), (exit_code, rounds))

    # Times that are slower in the first round alone pass after the second.
    def test_a_time_slower_in_one_round_only_passes(self):
        exit_code, output, rounds = self._judge(pairs(DELAY, DELAY), pairs())

        self.assertEqual((0, 2), (exit_code, rounds))
        self.assertNotIn("::error::", output)

    # The splash slower in the first round and the whole UI in the second pass, because neither is slower twice.
    def test_another_time_slower_in_each_round_passes(self):
        exit_code, _, rounds = self._judge(pairs(splash_delay=DELAY), pairs(ui_delay=DELAY))

        self.assertEqual((0, 2), (exit_code, rounds))

    # A splash slower in both rounds fails, and the message names the splash alone and its delay in each round.
    def test_a_splash_slower_in_both_rounds_fails(self):
        exit_code, output, _ = self._judge(pairs(splash_delay=DELAY), pairs(splash_delay=DELAY + 10))

        self.assertEqual(1, exit_code)
        self.assertIn("::error::The app shows its splash later than the app of the base commit: by 81 ms in round 1 "
            "and by 91 ms in round 2", output)
        self.assertNotIn("shows its whole UI", output)

    # A whole UI slower in both rounds fails, and the message names the whole UI alone.
    def test_a_ui_slower_in_both_rounds_fails(self):
        exit_code, output, _ = self._judge(pairs(ui_delay=DELAY), pairs(ui_delay=DELAY))

        self.assertEqual(1, exit_code)
        self.assertIn("::error::The app shows its whole UI later", output)
        self.assertNotIn("shows its splash", output)

    # On macOS the same times are named, and the check passes.
    def test_a_time_slower_in_both_rounds_passes_on_macos(self):
        exit_code, output, _ = self._judge(pairs(DELAY, DELAY), pairs(DELAY, DELAY), system=desktop_speed.MACOS)

        self.assertEqual(0, exit_code)
        self.assertIn("The app shows its splash later", output)
        self.assertNotIn("::error::", output)


# What the check reads from the log of a start.
class LogTests(unittest.TestCase):
    # A start whose log lacks a compared time fails, and the message names the app and the phase.
    def test_a_missing_time_fails(self):
        for logged, missing in ((SPLASH, UI), (UI, SPLASH)):
            app = desktop_speed.App(desktop_speed.BASE, [sys.executable, "-c", f"print('Phase {logged} 1')"])
            output = io.StringIO()

            with (self.subTest(missing=missing), contextlib.redirect_stdout(output),
                self.assertRaises(SystemExit) as exited):
                app.start("Pair 1")

            self.assertEqual(1, exited.exception.code)
            self.assertIn(f"::error::The base app did not log the phase {missing}: exit code 0", output.getvalue())

    # The splash of the app on Photino counts, which that app logs under another name.
    def test_the_splash_of_the_app_on_photino_counts(self):
        app = desktop_speed.App(desktop_speed.BASE,
            [sys.executable, "-c", f"print('Phase PageShown 1\\nPhase {UI} 2')"])

        with contextlib.redirect_stdout(io.StringIO()):
            phases = app.start("Pair 1")

        self.assertEqual({SPLASH, UI}, set(phases))


if __name__ == "__main__":
    unittest.main()
