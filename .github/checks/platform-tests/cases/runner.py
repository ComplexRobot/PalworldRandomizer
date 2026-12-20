from typing import TextIO

from cases.case import Case
from cases.case_context import CaseContext
from cases.catalog import cases_for
from cases.key_observer import KeyObserver
from cases.key_press_record import KeyPressRecord
from cases.other_window import OtherWindow
from cases.target_profile import TargetProfile
from driver.clock import Clock
from driver.driver_error import DriverError
from driver.permission_refused import PermissionRefused
from driver.session import Session
from driver.step_failure import StepFailure
from driver.target import Target


# Runs the cases on one target, each in a session of its own, so that one failed case leaves the others to run.
class CaseRunner:
    # Runs on the target that the profile describes, with the other window and, in a browser, the key observer its
    # driver supplies, each or None, measures time with the clock and prints to the output.
    def __init__(self, profile: TargetProfile, target: Target, clock: Clock, output: TextIO,
        other_window: OtherWindow | None, key_observer: KeyObserver | None) -> None:
        self._profile = profile
        self._target = target
        self._clock = clock
        self._output = output
        self._other_window = other_window
        self._key_observer = key_observer

    # Runs every case of cases_for, prints a verdict for each with the key presses its browser measured, and returns
    # the process's exit code: 0 when at least one case ran and none failed, else 1.
    def run(self) -> int:
        cases = cases_for(self._profile)
        self._print(f"{len(cases)} cases on {self._profile.name}.")

        if not cases:
            self._print(f"::error::No case applies to {self._profile.name}.")
            return 1

        passed = sum(self._run_case(case) for case in cases)
        self._print(f"{passed} of {len(cases)} cases passed on {self._profile.name}.")
        return 0 if passed == len(cases) else 1

    # Runs the case in a session of its own, prints its verdict and its key presses, and returns whether it passed. A
    # pass names the keys the browser kept, which only headless tests cover. A permission refusal that the driver
    # raises runs the case once more under a warning annotation that names it, and a pass after it names it again. A
    # refusal on that retry fails the case under its own error annotation that names it, so that a developer can tell
    # a runner's fault from the app's. Any other failure fails the case at once. The refusal is the one that the case
    # is retried after, or None on the case's first run.
    def _run_case(self, case: Case, refusal: PermissionRefused | None = None) -> bool:
        presses: list[KeyPressRecord] = []

        try:
            with Session(case.name, self._target, self._clock, self._output) as session:
                context = CaseContext(session, self._profile, self._other_window, self._key_observer)
                presses = context.key_presses
                case.run(context)
        except PermissionRefused as refused:
            if refusal is None:
                self._print(f"::warning title=Permission refused::{self._profile.name}, {case.name}: {refused}. "
                    "Retrying the case once.")
                return self._run_case(case, refused)

            self._print(f"::error title=Permission refused::{self._profile.name}, {case.name}: {refused}, also on "
                "the one retry.")
            return False
        except (StepFailure, DriverError) as failure:
            self._print(f"FAIL {case.name}: {failure}")
            self._print_presses(case, presses)
            return False

        kept = [press.chord for press in presses if press.kept]
        retried = "" if refusal is None else f", on the one retry after {refusal}"
        browser_kept = f", with keys the browser kept: {', '.join(kept)}" if kept else ""
        self._print(f"PASS {case.name}{retried}{browser_kept}")
        self._print_presses(case, presses)
        return True

    # Prints each of the case's measured key presses, one line each.
    def _print_presses(self, case: Case, presses: list[KeyPressRecord]) -> None:
        for press in presses:
            self._print(f"KEY {case.name}: {press.text}")

    # Prints the line.
    def _print(self, line: str) -> None:
        print(line, file=self._output)
