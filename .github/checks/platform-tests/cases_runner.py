# Tests of CaseRunner, which browser_cases.py runs in a browser: one case's failure leaves the others to run, a refused
# permission is named and retried once, a missing other window fails its step, and a target with no case fails.
import unittest
from unittest import mock

from case_fakes.fault import Fault
from case_fakes.profiles import CHROME_ON_WINDOWS, MAC_DESKTOP, WINDOWS_DESKTOP
from case_fakes.simulated_target import SimulatedTarget
from cases.case_context import CaseContext
from cases.catalog import cases_for
from cases.operating_system import OperatingSystem
from cases.shortcut_cases import shortcut_cases
from cases.supplies import Supplies
from driver.control import Control
from driver.driver_error import DriverError
from driver.permission_refused import PermissionRefused
from driver.session import Session
from driver.step_failure import StepFailure
from driver.window_state import WindowState


# The number of cases on the simulated macOS desktop.
MAC_CASES = len(cases_for(MAC_DESKTOP))


# CaseRunner on the simulated app.
class CaseRunnerTests(unittest.TestCase):
    # A fault fails the cases it breaks, the other cases still run and pass, and the runner exits with 1.
    def test_a_failed_case_leaves_the_others_to_run(self) -> None:
        simulated = SimulatedTarget(WINDOWS_DESKTOP, frozenset({Fault.CLICK_SELECTS_NOTHING}))

        exit_code = simulated.runner().run()

        lines = simulated.output.getvalue().splitlines()
        count = len(cases_for(WINDOWS_DESKTOP))
        passed = sum(line.startswith("PASS ") for line in lines)
        self.assertEqual(1, exit_code)
        self.assertTrue(any(line.startswith("FAIL Dragging a tab reorders the tabs: click tab 1: expected tab 1 "
            "selected within 10.0 seconds") for line in lines))
        self.assertIn("PASS The plus adds one selected tab", lines)
        self.assertIn("PASS Alt+Left and Alt+Right do nothing while no page has a history", lines)
        self.assertLess(passed, count)
        self.assertEqual(f"{passed} of {count} cases passed on Windows desktop.", lines[-1])

    # A fault: the system refuses the Accessibility permission for every read during the first case's first run, and
    # grants it again on the retry. The case runs once more, the refusal is named on both runs, and every case passes.
    def test_a_refusal_that_clears_on_the_one_retry_is_named_and_passes(self) -> None:
        exit_code, output, starts = _run_with_error_in_first_starts(PermissionRefused("Accessibility"), 1)

        self.assertEqual(0, exit_code)
        self.assertIn("::warning title=Permission refused::macOS desktop, The plus adds one selected tab: the system "
            "refused the permission Accessibility. Retrying the case once.\n", output)
        self.assertIn("PASS The plus adds one selected tab, on the one retry after the system refused the permission "
            "Accessibility\n", output)
        self.assertEqual(MAC_CASES + 1, starts)
        self.assertIn(f"{MAC_CASES} of {MAC_CASES} cases passed on macOS desktop.", output)

    # A fault: the system refuses the Accessibility permission for every read on the first case's first run and on its
    # retry. The case fails under an annotation that names the refusal, after one retry and no second one.
    def test_a_refusal_that_recurs_on_the_one_retry_is_named_and_fails_the_case(self) -> None:
        exit_code, output, starts = _run_with_error_in_first_starts(PermissionRefused("Accessibility"), 2)

        self.assertEqual(1, exit_code)
        self.assertIn("::warning title=Permission refused::macOS desktop, The plus adds one selected tab: the system "
            "refused the permission Accessibility. Retrying the case once.\n", output)
        self.assertIn("::error title=Permission refused::macOS desktop, The plus adds one selected tab: the system "
            "refused the permission Accessibility, also on the one retry.\n", output)
        self.assertEqual(1, output.count("Retrying the case once."))
        self.assertEqual(MAC_CASES + 1, starts)
        self.assertIn(f"{MAC_CASES - 1} of {MAC_CASES} cases passed on macOS desktop.", output)

    # A fault: every read during the first case's first run fails with a driver error that names no refusal. The case
    # fails at once, with no retry.
    def test_a_failure_that_is_no_refusal_fails_at_once_without_a_retry(self) -> None:
        exit_code, output, starts = _run_with_error_in_first_starts(DriverError("a planted read failure"), 1)

        self.assertEqual(1, exit_code)
        self.assertIn("FAIL The plus adds one selected tab: a planted read failure\n", output)
        self.assertNotIn("Retrying", output)
        self.assertNotIn("Permission refused", output)
        self.assertEqual(MAC_CASES, starts)
        self.assertIn(f"{MAC_CASES - 1} of {MAC_CASES} cases passed on macOS desktop.", output)

    # A fault: the driver supplies no other window. The step that opens one fails and names it.
    def test_a_missing_other_window_fails_its_step(self) -> None:
        simulated = SimulatedTarget(WINDOWS_DESKTOP)

        with (Session("open a window", simulated.target, simulated.clock, simulated.output) as session,
            self.assertRaises(StepFailure) as raised):
            CaseContext(session, WINDOWS_DESKTOP, Supplies()).other_window("open another window over the strip")

        self.assertIn("open another window over the strip: expected another app's window from the driver; last "
            "observed the driver supplies none", str(raised.exception))

    # The output tells which presses the browser kept, in the browser's state at each press, and which reached the
    # app: a pass names the kept keys, and a line for each press follows its verdict. Chrome started each case with the
    # same tabs, also after Control+W had closed the page's.
    def test_the_output_tells_kept_presses_from_delivered_ones(self) -> None:
        simulated = SimulatedTarget(CHROME_ON_WINDOWS)

        exit_code = simulated.runner().run()

        lines = simulated.output.getvalue().splitlines()
        self.assertEqual(0, exit_code)
        self.assertIn("PASS Control+T adds a selected tab, with keys the browser kept: Control+T", lines)
        self.assertIn("KEY Control+T adds a selected tab: Control+T kept by the browser with 2 browser tabs, 1 closed: "
            "keydown not seen in the page, browser handled the key; the headless tests "
            "Control keys add, close and bring back tabs cover the app's reaction", lines)
        self.assertIn("PASS Control+Tab selects the next tab, with keys the browser kept: Control+Tab", lines)
        self.assertIn("PASS Control+1 to Control+3 select their tabs", lines)
        self.assertIn("KEY Control+1 to Control+3 select their tabs: Control+1 delivered to the page with 2 browser "
            "tabs, 1 closed: keydown seen in the page, browser left the key", lines)
        self.assertTrue(any(line.startswith("KEY Control+Shift+T brings back the tab closed last: Control+Shift+T kept "
            "by the browser with 2 browser tabs, 1 closed") for line in lines))
        self.assertEqual(5, sum(" kept by the browser " in line for line in lines if line.startswith("KEY ")))
        self.assertEqual(16, sum(line.startswith("KEY ") for line in lines))

    # A fault: the browser driver supplies no key observer. Each key case fails, and no other case.
    def test_a_missing_key_observer_fails_every_key_case(self) -> None:
        simulated = SimulatedTarget(CHROME_ON_WINDOWS, observe=lambda browser, app, clock: (browser, None))

        exit_code = simulated.runner().run()

        failures = [line for line in simulated.output.getvalue().splitlines() if line.startswith("FAIL ")]
        self.assertEqual(1, exit_code)
        self.assertIn("FAIL Control+T adds a selected tab: press Control+T: expected a measure of where the key went "
            "from the driver; last observed the driver supplies none", failures)
        self.assertEqual([case.name for case in shortcut_cases(OperatingSystem.WINDOWS)],
            [failure.removeprefix("FAIL ").split(": ")[0] for failure in failures])

    # A fault: no case applies to the target. The runner fails rather than passing on nothing.
    def test_a_target_with_no_case_fails(self) -> None:
        simulated = SimulatedTarget(WINDOWS_DESKTOP)

        with mock.patch("cases.runner.cases_for", return_value=()):
            exit_code = simulated.runner().run()

        self.assertEqual(1, exit_code)
        self.assertIn("::error::No case applies to Windows desktop.", simulated.output.getvalue())


# Runs every case on the simulated macOS desktop with the error raised by each read of the app window's controls and
# state while the app runs for the first, up to the failing_starts-th time. Returns the runner's exit code, its output
# and the number of app starts.
def _run_with_error_in_first_starts(error: DriverError, failing_starts: int) -> tuple[int, str, int]:
    simulated = SimulatedTarget(MAC_DESKTOP)
    app = simulated.app
    read_controls = app.read_controls
    read_window = app.read_window

    with mock.patch.object(app, "start", wraps=app.start) as start:
        # Raises the error during the first starts, and reads the app's controls after them.
        def controls() -> Control:
            if start.call_count <= failing_starts:
                raise error

            return read_controls()

        # Raises the error during the first starts, and reads the app window's state after them.
        def window() -> WindowState:
            if start.call_count <= failing_starts:
                raise error

            return read_window()

        with (mock.patch.object(app, "read_controls", side_effect=controls),
            mock.patch.object(app, "read_window", side_effect=window)):
            exit_code = simulated.runner().run()

    return exit_code, simulated.output.getvalue(), start.call_count
