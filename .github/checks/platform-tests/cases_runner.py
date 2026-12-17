# Tests of CaseRunner, the entry point a system's driver calls: one case's failure leaves the others to run, a refused
# permission is named, a missing other window fails its case, and a target with no case fails.
import unittest
from unittest import mock

from case_fakes.fault import Fault
from case_fakes.profiles import CHROME_ON_WINDOWS, MAC_DESKTOP, WINDOWS_DESKTOP
from case_fakes.simulated_target import SimulatedTarget
from driver.permission_refused import PermissionRefused


# CaseRunner on the simulated app.
class CaseRunnerTests(unittest.TestCase):
    # A fault fails the cases it breaks, the other cases still run and pass, and the runner exits with 1.
    def test_a_failed_case_leaves_the_others_to_run(self) -> None:
        simulated = SimulatedTarget(WINDOWS_DESKTOP, frozenset({Fault.CLICK_SELECTS_NOTHING}))

        exit_code = simulated.runner().run()

        output = simulated.output.getvalue()
        self.assertEqual(1, exit_code)
        self.assertIn("FAIL A click on a tab selects it: click tab 1: expected tab 1 selected within 10.0 seconds",
            output)
        self.assertIn("PASS Typed text goes into the search box", output)
        self.assertIn("PASS The window buttons maximize, restore and minimize", output)
        self.assertNotIn("31 of 31 cases passed", output)

    # A fault: the system refuses the accessibility permission for every read. Every case fails under an annotation
    # that names the refusal and asks for one re-run of the job (platform decision 27).
    def test_a_refused_permission_is_named_and_fails_the_run(self) -> None:
        simulated = SimulatedTarget(MAC_DESKTOP)
        refusal = PermissionRefused("Accessibility")

        with (mock.patch.object(simulated.app, "read_controls", side_effect=refusal),
            mock.patch.object(simulated.app, "read_window", side_effect=refusal)):
            exit_code = simulated.runner().run()

        output = simulated.output.getvalue()
        self.assertEqual(1, exit_code)
        self.assertIn("::error title=Permission refused::macOS desktop, The plus adds one selected tab: the system "
            "refused the permission Accessibility. Re-run the failed job once (platform decision 27).", output)
        self.assertIn("0 of 40 cases passed on macOS desktop.", output)

    # A fault: the driver supplies no other window. The case of the release over another window fails and names it.
    def test_a_missing_other_window_fails_its_case(self) -> None:
        simulated = SimulatedTarget(WINDOWS_DESKTOP)

        exit_code = simulated.runner(with_other_window=False).run()

        self.assertEqual(1, exit_code)
        self.assertIn("FAIL A release over another window ends a tab drag: open another window over the strip: "
            "expected another app's window from the driver; last observed the driver supplies none",
            simulated.output.getvalue())
        self.assertIn("30 of 31 cases passed on Windows desktop.", simulated.output.getvalue())

    # The output tells which presses the browser kept, in the browser's state at each press, and which reached the
    # app: a pass names the kept keys, and a line for each press follows its verdict. Chrome kept the restore key only
    # once Control+W had closed its own tab in an earlier case, and each of the two presses of the cycling keys.
    def test_the_output_tells_kept_presses_from_delivered_ones(self) -> None:
        simulated = SimulatedTarget(CHROME_ON_WINDOWS)

        exit_code = simulated.runner().run()

        lines = simulated.output.getvalue().splitlines()
        self.assertEqual(0, exit_code)
        self.assertIn("PASS Control+T adds a selected tab, with keys the browser kept: Control+T", lines)
        self.assertIn("KEY Control+T adds a selected tab: Control+T kept by the browser with 0 closed browser tabs: "
            "keydown not seen in the page, browser handled the key; the headless tests CtrlTAddsATab cover the app's "
            "reaction", lines)
        self.assertIn("PASS Control+Tab selects the next tab, after the last the first, with keys the browser kept: "
            "Control+Tab, Control+Tab", lines)
        self.assertIn("PASS Control+1 selects tab 1", lines)
        self.assertIn("KEY Control+1 selects tab 1: Control+1 delivered to the page with 0 closed browser tabs: "
            "keydown seen in the page, browser left the key", lines)
        self.assertTrue(any(line.startswith("KEY Control+Shift+T brings back the tab closed last: Control+Shift+T kept "
            "by the browser with 1 closed browser tabs") for line in lines))
        self.assertEqual(7, sum(" kept by the browser " in line for line in lines if line.startswith("KEY ")))
        self.assertEqual(18, sum(line.startswith("KEY ") for line in lines))

    # A fault: the browser driver supplies no key observer. Each key case fails, and no other case.
    def test_a_missing_key_observer_fails_every_key_case(self) -> None:
        simulated = SimulatedTarget(CHROME_ON_WINDOWS)
        simulated.key_observer = None

        exit_code = simulated.runner().run()

        output = simulated.output.getvalue()
        self.assertEqual(1, exit_code)
        self.assertIn("FAIL Control+T adds a selected tab: press Control+T: expected the browser driver's measure of "
            "where the key went; last observed no key observer", output)
        self.assertIn("9 of 25 cases passed on Chrome on Windows.", output)

    # A fault: no case applies to the target. The runner fails rather than passing on nothing.
    def test_a_target_with_no_case_fails(self) -> None:
        simulated = SimulatedTarget(WINDOWS_DESKTOP)

        with mock.patch("cases.runner.cases_for", return_value=()):
            exit_code = simulated.runner().run()

        self.assertEqual(1, exit_code)
        self.assertIn("::error::No case applies to Windows desktop.", simulated.output.getvalue())
