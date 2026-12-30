# Usage: python3 -B desktop_speed_cases.py
# Tests of what desktop_speed.py decides: on made-up times of both apps, by the rule of macOS and by that of the other
# systems, and on a process that logs one of the two compared times and exits. Needs what desktop_speed.py needs.
import contextlib
import io
import sys
import unittest
from unittest import mock

import desktop_speed
from desktop_speed import MAC_MARGINS, MAC_PAIRS
from driver.systems import MAC, WINDOWS
from start_speed import BASE, FASTEST, PAIRS, SPLASH, UI

COMMIT = "0123456789abcdef0123456789abcdef01234567"
SPLASH_AFTER = 360
UI_AFTER = 500
# How far each start of a round is from the times above, in milliseconds, for the base and for the app with the change.
# Neither app is faster than the other by them.
BASE_NOISE = [0, 12, -5, 8, -9, 3, 15, -2, 6, -11]
CHANGED_NOISE = [7, -8, 11, -3, 4, 14, -10, 1, -6, 9]
DELAY = 80
# How far a delay lies from a margin of macOS in the tests, in milliseconds.
STEP = 10
# How much later a start shows its whole UI when other work of the computer slows it down, in milliseconds.
HINDRANCE = 5000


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
        comparison = desktop_speed.comparison_on(system)
        rounds = comparison.compare_rounds(iter(measured).__next__)
        output = io.StringIO()
        exit_code = 0

        with contextlib.redirect_stdout(output):
            comparison.print_table(rounds)

            try:
                comparison.judge(rounds, COMMIT)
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

    # A splash slower in both rounds fails, and the message names the splash alone, the commit of the base and the delay
    # in each round.
    def test_a_splash_slower_in_both_rounds_fails(self):
        exit_code, output, _ = self._judge(pairs(splash_delay=DELAY), pairs(splash_delay=DELAY + 10))

        self.assertEqual(1, exit_code)
        self.assertIn(f"::error::The app shows its splash later than the app of commit {COMMIT}: by 81 ms in round 1 "
            f"and by 91 ms in round 2, as the difference of the medians of {PAIRS} starts each.", output)
        self.assertIn("Everything that landed after that commit counts too.", output)
        self.assertNotIn("shows its whole UI", output)

    # A whole UI slower in both rounds fails, and the message names the whole UI alone.
    def test_a_ui_slower_in_both_rounds_fails(self):
        exit_code, output, _ = self._judge(pairs(ui_delay=DELAY), pairs(ui_delay=DELAY))

        self.assertEqual(1, exit_code)
        self.assertIn("::error::The app shows its whole UI later", output)
        self.assertNotIn("shows its splash", output)

    # On macOS, delays below the margins pass after one round.
    def test_delays_below_the_margins_pass_on_macos(self):
        exit_code, _, rounds = self._judge(pairs(MAC_MARGINS[SPLASH] - STEP, MAC_MARGINS[UI] - STEP), system=MAC)

        self.assertEqual((0, 1), (exit_code, rounds))

    # On macOS, a time beyond its margin in both rounds fails, and the message names that time alone, the commit of the
    # base and the delay in each round.
    def test_a_time_beyond_its_margin_in_both_rounds_fails_on_macos(self):
        for phase, delay_name, shown, other in ((SPLASH, "splash_delay", "splash", "whole UI"),
            (UI, "ui_delay", "whole UI", "splash")):
            delay = MAC_MARGINS[phase] + STEP
            slower = pairs(**{delay_name: delay})
            exit_code, output, _ = self._judge(slower, slower, system=MAC)

            with self.subTest(shown=shown):
                self.assertEqual(1, exit_code)
                self.assertIn(f"::error::The app shows its {shown} later than the app of commit {COMMIT}: by {delay} "
                    f"ms in round 1 and by {delay} ms in round 2, as the difference of the means of the {FASTEST} "
                    f"fastest of {MAC_PAIRS} starts each.", output)
                self.assertNotIn(f"shows its {other}", output)

    # On macOS, a time beyond its margin in the first round alone passes after the second.
    def test_a_time_beyond_its_margin_in_one_round_only_passes_on_macos(self):
        exit_code, output, rounds = self._judge(pairs(ui_delay=MAC_MARGINS[UI] + STEP), pairs(), system=MAC)

        self.assertEqual((0, 2), (exit_code, rounds))
        self.assertNotIn("::error::", output)

    # On macOS, starts that other work of the computer slowed down do not count while FASTEST others remain.
    def test_hindered_starts_do_not_count_on_macos(self):
        hindered = [(base, {**changed, UI: changed[UI] + (HINDRANCE if number >= FASTEST else 0)})
            for number, (base, changed) in enumerate(pairs())]
        exit_code, _, rounds = self._judge(hindered, system=MAC)

        self.assertEqual((0, 1), (exit_code, rounds))


# How often the check starts the apps.
class PairTests(unittest.TestCase):
    # Each app starts once to warm up, and then as often as the rule of the system asks for.
    def test_each_app_starts_as_often_as_the_rule_asks(self):
        for system, count in ((WINDOWS, PAIRS), (MAC, MAC_PAIRS)):
            app = mock.Mock()
            app.start.return_value = {SPLASH: SPLASH_AFTER, UI: UI_AFTER}

            with self.subTest(system), contextlib.redirect_stdout(io.StringIO()):
                desktop_speed.comparison_on(system).run(app, app, COMMIT)

            self.assertEqual(2 * (1 + count), app.start.call_count)


# What the check reads from the log of a start.
class LogTests(unittest.TestCase):
    # A start whose log lacks a compared time fails, and the message names the app and the phase.
    def test_a_missing_time_fails(self):
        for logged, missing in ((SPLASH, UI), (UI, SPLASH)):
            app = desktop_speed.App(BASE, [sys.executable, "-c", f"print('Phase {logged} 1')"])
            output = io.StringIO()

            with (self.subTest(missing=missing), contextlib.redirect_stdout(output),
                self.assertRaises(SystemExit) as exited):
                app.start("Pair 1")

            self.assertEqual(1, exited.exception.code)
            self.assertIn(f"::error::The base app did not log the phase {missing}: exit code 0", output.getvalue())


if __name__ == "__main__":
    unittest.main()
