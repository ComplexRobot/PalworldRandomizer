# Trial, never lands: repeats the TextEdit case of the macOS driver tests in this job's session, after the whole
# suite ran, and prints what each repetition measured. Repetitions of the unchanged case come first. Then come
# repetitions with every accessibility attribute read timed, on TextEdit as set up by the case, on TextEdit with its
# spelling and text checking settings turned off, and on the app's own search box as a control. Each line starts with
# TRIAL. Nothing here retries a read or changes a timeout.
import re
import subprocess
import time
import unittest
from collections.abc import Callable, Iterator
from contextlib import ExitStack, contextmanager
from datetime import UTC, datetime

import macos_desktop
from driver.driver_error import DriverError
from macos.accessibility import Accessibility, Element

REPETITIONS = 30
TEXT_EDIT_CASE = "test_clicks_typed_text_and_option_left_reach_a_text_editors_text_box"
APP_CASE = "test_a_click_typed_text_and_option_left_reach_the_search_box"
SLOW_SECONDS = 1.0
TEXT_EDIT_DOMAIN = "com.apple.TextEdit"
TEXT_EDIT_CHECKING = ("CheckSpellingWhileTyping", "CheckGrammarWithSpelling", "CorrectSpellingAutomatically")
GLOBAL_CHECKING = ("NSAutomaticSpellingCorrectionEnabled", "NSAutomaticCapitalizationEnabled",
    "NSAutomaticTextCompletionEnabled", "NSAutomaticInlinePredictionEnabled", "NSAutomaticPeriodSubstitutionEnabled")
GLOBAL_DOMAIN = "-g"

type Call = tuple[str, float, tuple[str, ...], str]


# The repetitions, run in the order of their names.
class MacTextEditTrial(unittest.TestCase):
    # The unchanged TextEdit case, REPETITIONS times, with no timing of reads.
    def test_1_unchanged_text_edit_case(self) -> None:
        _repeat("unchanged", TEXT_EDIT_CASE, None)

    # The TextEdit case with every attribute read timed.
    def test_2_timed_text_edit_case(self) -> None:
        _repeat("timed", TEXT_EDIT_CASE, self._timed_calls())

    # The TextEdit case with every attribute read timed, while TextEdit's spelling, grammar and correction settings
    # and the system's text checking settings are off.
    def test_3_timed_text_edit_case_without_text_checking(self) -> None:
        for domain, names in ((TEXT_EDIT_DOMAIN, TEXT_EDIT_CHECKING), (GLOBAL_DOMAIN, GLOBAL_CHECKING)):
            for name in names:
                self.addCleanup(_restore(domain, name))
                subprocess.run(["defaults", "write", domain, name, "-bool", "false"], check=True)

        _repeat("checking-off", TEXT_EDIT_CASE, self._timed_calls())

    # The case on the app's own search box with every attribute read timed, a target without TextEdit.
    def test_4_timed_app_case(self) -> None:
        _repeat("app-control", APP_CASE, self._timed_calls())

    # Times every attribute read until the test ends, and returns the list the reads go to.
    def _timed_calls(self) -> list[Call]:
        calls: list[Call] = []
        original = Accessibility.attributes
        setattr(Accessibility, "attributes", _timed(original, calls))
        self.addCleanup(setattr, Accessibility, "attributes", original)
        return calls


# Runs the case of the driver tests REPETITIONS times and prints a line per repetition and a summary.
def _repeat(label: str, case_name: str, calls: list[Call] | None) -> None:
    outcomes: dict[str, int] = {}
    no_answers: list[str] = []
    slowest: list[float] = []

    for index in range(1, REPETITIONS + 1):
        if calls is not None:
            calls.clear()

        case = macos_desktop.MacDesktopDriverTests(case_name)
        result = unittest.TestResult()
        began = _now()
        started = time.monotonic()
        case.run(result)
        seconds = time.monotonic() - started
        problems = [text for _, text in result.errors + result.failures]
        outcome = "ok" if result.wasSuccessful() else problems[-1].strip().splitlines()[-1]
        outcomes[outcome] = outcomes.get(outcome, 0) + 1
        lines = re.findall(r'macos_desktop\.py", line (\d+)', problems[-1]) if problems else []
        spelling = [line for line in _output(case).splitlines() if "NSSpellServer" in line]
        print(f"TRIAL {label} {index}/{REPETITIONS} began {began} took {seconds:.2f}s outcome {outcome} "
            f"case lines {lines} spell server lines {len(spelling)}", flush=True)

        for line in spelling:
            print(f"TRIAL {label} {index} spell {line}", flush=True)

        if calls is not None:
            _print_calls(label, index, calls, no_answers, slowest)

    print(f"TRIAL {label} summary outcomes {outcomes}", flush=True)

    if calls is not None:
        print(f"TRIAL {label} summary no-answer reads {len(no_answers)}: {no_answers}", flush=True)
        print(f"TRIAL {label} summary slowest read per repetition {sorted(slowest, reverse=True)}", flush=True)


# Prints the reads of one repetition that were slow or failed, and adds them to the summary lists.
def _print_calls(label: str, index: int, calls: list[Call], no_answers: list[str], slowest: list[float]) -> None:
    slowest.append(round(max((seconds for _, seconds, _, _ in calls), default=0.0), 3))
    print(f"TRIAL {label} {index} reads {len(calls)}", flush=True)

    for began, seconds, names, outcome in calls:
        if seconds >= SLOW_SECONDS or outcome != "answered":
            print(f"TRIAL {label} {index} read began {began} took {seconds:.3f}s names {names} outcome {outcome}",
                flush=True)

        if outcome.startswith("NoAnswer"):
            no_answers.append(f"{index}: {names} {seconds:.3f}s at {began}")


# The output of the process the case started last.
def _output(case: macos_desktop.MacDesktopDriverTests) -> str:
    return "\n".join(case.desktop.app.logs().values())


# The attribute read, timed: each read goes to the calls with its start, its seconds and how it ended.
def _timed(original: Callable[..., object], calls: list[Call]) -> Callable[..., object]:
    # The timed read.
    @contextmanager
    def attributes(accessibility: Accessibility, element: Element,
        names: tuple[str, ...]) -> Iterator[dict[str, object] | None]:
        began = _now()
        started = time.monotonic()

        with ExitStack() as read:
            try:
                values = read.enter_context(original(accessibility, element, names))
            except DriverError as error:
                calls.append((began, time.monotonic() - started, names, f"{type(error).__name__}: {error}"))
                raise

            calls.append((began, time.monotonic() - started, names, "answered" if values is not None else "gone"))
            yield values

    return attributes


# A callback that puts the setting back as it was: deleted when it was not set, else written back.
def _restore(domain: str, name: str) -> Callable[[], None]:
    before = subprocess.run(["defaults", "read", domain, name], capture_output=True, text=True, check=False)

    if before.returncode != 0:
        return lambda: subprocess.run(["defaults", "delete", domain, name], check=False) and None

    value = before.stdout.strip()
    return lambda: subprocess.run(["defaults", "write", domain, name, "-bool", "true" if value == "1" else "false"],
        check=False) and None


# The time now in UTC, to the millisecond, as the job log writes it.
def _now() -> str:
    return datetime.now(UTC).strftime("%H:%M:%S.%f")[:-3]
