# Trial only, never landed. Under xfwm4 only: runs the unchanged live cases of the middle button and of the drag, and
# copies of their steps that read the pointer through the session's waits, 50 times each, round by round, with a
# separate X client, release_hold_fixture.py, in one of three modes: no grab; a synchronous grab on the root window that
# replays every press at once (lag off); or the same grab holding the case's press until the test has read the pointer
# once after the driver's next pointer input (lag on). Prints for each run what the X server handled in which order,
# with its server time, and the outcome, then the counts for each kind of run.
import json
import os
import select
import subprocess
import sys
import time
import unittest
from pathlib import Path

from Xlib import X

from driver.key import Key
from driver.mouse_button import MouseButton
from driver.point import Point
from driver.role import Role
from driver.session import Session
from linux.x_server import XServer
from linux_live_driver import EDGE_OFFSET, LIMIT_SECONDS, WORD, InputTests, LiveTest

MIDDLE_CASE = "test_a_pressed_key_and_middle_button_stay_down_until_released"
DRAG_CASE = "test_a_held_button_drags_a_selection_over_the_text"
MIDDLE_READS = "test_middle_button_with_condition_reads"
DRAG_READS = "test_drag_with_condition_reads"
REPETITIONS = 50
FIXTURE = Path(__file__).with_name("release_hold_fixture.py")
ANSWER_LIMIT_SECONDS = 60
QUIT_LIMIT_SECONDS = 10
XFWM4 = "Xfwm4"
NO_GRAB = "no grab"
LAG_OFF = "lag off"
LAG_ON = "lag on"
DIRECT = "direct"
CONDITION = "condition"
MIDDLE = "middle"
DRAG = "drag"
HELD_PRESS = {MIDDLE: (2, 1), DRAG: (1, 2)}
HELD_STEP = {MIDDLE: "release the middle button", DRAG: "drag to the start"}
CASES = {(MIDDLE, DIRECT): MIDDLE_CASE, (DRAG, DIRECT): DRAG_CASE, (MIDDLE, CONDITION): MIDDLE_READS,
    (DRAG, CONDITION): DRAG_READS}
KINDS = [(path, DIRECT, lag) for path in (MIDDLE, DRAG) for lag in (NO_GRAB, LAG_OFF, LAG_ON)] + [
    (path, CONDITION, lag) for path in (MIDDLE, DRAG) for lag in (LAG_OFF, LAG_ON)]


# Prints one line of the trial's evidence to the stream of the test runner.
def report(text: str) -> None:
    print(f"PROOF {text}", file=sys.stderr, flush=True)


# Every kind of run, round by round, 50 rounds.
def load_tests(loader: unittest.TestLoader, standard_tests: unittest.TestSuite,
    pattern: str | None) -> unittest.TestSuite:
    suite = HeldSuite()

    for repetition in range(1, REPETITIONS + 1):
        for kind in KINDS:
            path, reads, _ = kind
            test = (InputTests if reads == DIRECT else ConditionReads)(CASES[(path, reads)])
            setattr(test, "proof_kind", (kind, repetition))
            suite.addTest(test)

    return suite


# The name of the window manager of the session.
def window_manager_name() -> str:
    server = XServer()

    try:
        return server.text("_NET_WM_NAME", server.values("_NET_SUPPORTING_WM_CHECK")[0])
    finally:
        server.close()


# The steps of the two cases, with each read of the pointer through the session's waits, with the same expected values,
# the same key checks and the same limit, and each read kept with its time.
class ConditionReads(LiveTest):
    reads: list[tuple[str, float, float, float, int]]

    # The steps of the middle button case.
    def test_middle_button_with_condition_reads(self) -> None:
        device = self.target.input_device
        self.reads = []

        with self.session() as session:
            session.actions.move(self.only_control(session, "find the search box", Role.TEXT_BOX).bounds.center)
            device.press_key(Key.CONTROL)
            session.defer(lambda: device.release_key(Key.CONTROL))
            device.press_button(MouseButton.MIDDLE)
            session.defer(lambda: device.release_button(MouseButton.MIDDLE))
            self.assertTrue(self.key_is_down("Control_L"))
            self.wait_for_mask(session, "press the middle button", X.Button2Mask)
            device.release_button(MouseButton.MIDDLE)
            device.release_key(Key.CONTROL)
            self.assertFalse(self.key_is_down("Control_L"))
            self.wait_for_mask(session, HELD_STEP[MIDDLE], 0)

    # The steps of the drag case.
    def test_drag_with_condition_reads(self) -> None:
        self.reads = []

        with self.session() as session:
            box = self.type_into_search_box(session, WORD)
            end = Point(box.bounds.left + box.bounds.width - EDGE_OFFSET, round(box.bounds.center.top))
            start = Point(box.bounds.left + EDGE_OFFSET, round(box.bounds.center.top))
            session.actions.press(end)
            self.wait_for_pointer(session, "press at the end", (end, X.Button1Mask))
            session.actions.move(start)
            self.wait_for_pointer(session, HELD_STEP[DRAG], (start, X.Button1Mask))
            session.actions.release()
            self.wait_for_pointer(session, "release at the start", (start, 0))
            session.actions.type_text("z")
            self.wait_for_text(session, "drag over the text and type z", "z")

    # Reads the button mask until it is the expected one.
    def wait_for_mask(self, session: Session, step: str, mask: int) -> None:
        session.waits.wait_until(step, f"the button mask {mask}", lambda: self.logged_pointer(step),
            lambda state: state[1] == mask, LIMIT_SECONDS)

    # Reads the pointer's place and buttons until they are the expected ones.
    def wait_for_pointer(self, session: Session, step: str, expected: tuple[Point, int]) -> None:
        session.waits.wait_until(step, f"the pointer at {expected}", lambda: self.logged_pointer(step),
            lambda state: state == expected, LIMIT_SECONDS)

    # Reads the pointer and keeps the reading with its step and time.
    def logged_pointer(self, step: str) -> tuple[Point, int]:
        state = self.pointer()
        self.reads.append((step, time.monotonic(), state[0].left, state[0].top, state[1]))
        return state


# The fixture's process and its line protocol.
class FixtureProcess:
    # Starts the fixture and waits until it is ready.
    def __init__(self) -> None:
        self._process = subprocess.Popen([sys.executable, "-B", "-W", "error", str(FIXTURE)], stdin=subprocess.PIPE,
            stdout=subprocess.PIPE)
        self._pending = b""
        self._expect("ready")

    # Starts a test in the mode of lag, with the planned press and the id bases of the driver's and test's connections.
    def begin(self, lag: str, press: tuple[int, int], driver: int, test: int) -> None:
        self._send(f"begin {int(lag != NO_GRAB)} {int(lag == LAG_ON)} {press[0]} {press[1]} {driver} {test}")
        self._expect("begun")

    # Ends a test and returns the fixture's result for it.
    def end(self) -> dict[str, object]:
        self._send("end")
        results = [line for line in self._expect("ended") if line.startswith("result ")]
        return json.loads(results[-1][len("result "):]) if results else {}

    # Stops the fixture, which replays a press still held and ungrabs, and kills it when it does not exit in time.
    def quit(self) -> None:
        try:
            self._send("quit")
            self._process.wait(QUIT_LIMIT_SECONDS)
        except (OSError, subprocess.TimeoutExpired) as failure:
            report(f"fixture quit failed: {type(failure).__name__}: {failure}; killing it")
            self._process.kill()
            self._process.wait()

        for stream in (self._process.stdin, self._process.stdout):
            if stream is not None:
                stream.close()

        report(f"fixture exited with code {self._process.returncode}")

    # Sends one command line.
    def _send(self, line: str) -> None:
        stream = self._process.stdin

        if stream is None:
            raise RuntimeError("the fixture has no input")

        stream.write(f"{line}\n".encode())
        stream.flush()

    # Reads lines until the word, prints the others and returns them. Fails after 60 seconds or when the fixture ends.
    def _expect(self, word: str) -> list[str]:
        stream = self._process.stdout

        if stream is None:
            raise RuntimeError("the fixture has no output")

        lines: list[str] = []
        deadline = time.monotonic() + ANSWER_LIMIT_SECONDS

        while True:
            while b"\n" in self._pending:
                raw, self._pending = self._pending.split(b"\n", 1)
                line = raw.decode(errors="replace")

                if line == word:
                    return lines

                lines.append(line)

                if not line.startswith("result "):
                    report(f"fixture: {line}")

            remaining = deadline - time.monotonic()

            if remaining <= 0:
                raise RuntimeError(f"the fixture did not answer {word} within {ANSWER_LIMIT_SECONDS} seconds")

            readable, _, _ = select.select([stream], [], [], remaining)

            if readable:
                chunk = os.read(stream.fileno(), 65536)

                if not chunk:
                    raise RuntimeError(f"the fixture exited with code {self._process.poll()} before {word}")

                self._pending += chunk


# The suite of the proof: starts the fixture, sets its mode before each test, takes its result after each test and
# prints the counts. Runs nothing under another window manager than xfwm4.
class HeldSuite(unittest.TestSuite):
    # Runs the tests with the fixture.
    def run(self, result: unittest.TestResult, debug: bool = False) -> unittest.TestResult:
        name = window_manager_name()

        if name != XFWM4:
            report(f"skipped: the window manager is {name!r}, not {XFWM4!r}")
            return result

        fixture = FixtureProcess()
        runs: list[dict[str, object]] = []
        before: dict[str, int] = {}
        start_test = result.startTest
        stop_test = result.stopTest

        # Sets the fixture's mode for the test, then starts it.
        def started(test: unittest.TestCase) -> None:
            kind, _ = getattr(test, "proof_kind")
            server = getattr(test, "server")
            state = getattr(test, "state")
            before.update(failures=len(result.failures), errors=len(result.errors), skipped=len(result.skipped))
            fixture.begin(kind[2], HELD_PRESS[kind[0]], getattr(server, "_display").display.info.resource_id_base,
                state.display.info.resource_id_base)
            start_test(test)

        # Ends the test, then takes the fixture's result and the outcome.
        def stopped(test: unittest.TestCase) -> None:
            stop_test(test)
            kind, repetition = getattr(test, "proof_kind")
            found = fixture.end()
            run = {"kind": kind, "repetition": repetition, "outcome": outcome(result, before), "fixture": found,
                "reads": reads_of(test, kind)}
            runs.append(run)
            report(f"run {' / '.join(kind)} {repetition}: {json.dumps(run)}")

        setattr(result, "startTest", started)
        setattr(result, "stopTest", stopped)

        try:
            return super().run(result, debug)
        finally:
            delattr(result, "startTest")
            delattr(result, "stopTest")
            fixture.quit()
            summarize(runs)


# The outcome of the test that just ended: pass, or the kind, the place and the message of its failure.
def outcome(result: unittest.TestResult, before: dict[str, int]) -> dict[str, object]:
    for label, found, count in (("fail", result.failures, before["failures"]), ("error", result.errors,
        before["errors"])):
        if len(found) > count:
            lines = [line.strip() for line in found[-1][1].splitlines() if line.strip()]
            places = [line for line in lines if line.startswith("File ") and ("linux_live_driver.py" in line
                or "linux_live_release_proof.py" in line)]
            place = places[-1].split("/")[-1] if places else ""
            return {"result": label, "place": place, "message": lines[-1] if lines else ""}

    return {"result": "skip" if len(result.skipped) > before["skipped"] else "pass"}


# The readings of the held step of a test with condition reads: the time of each since the first, and its state.
def reads_of(test: unittest.TestCase, kind: tuple[str, str, str]) -> list[tuple[float, float, float, int]] | None:
    reads = getattr(test, "reads", None)

    if reads is None:
        return None

    held = [read for read in reads if read[0] == HELD_STEP[kind[0]]]
    return [(round((read[1] - held[0][1]) * 1000, 2), read[2], read[3], read[4]) for read in held]


# Prints the counts for each kind of run.
def summarize(runs: list[dict[str, object]]) -> None:
    for kind in KINDS:
        chosen = [run for run in runs if run["kind"] == kind]
        outcomes: dict[str, int] = {}
        stale: dict[str, int] = {}
        released: dict[str, int] = {}
        wm_after_read: dict[str, int] = {}
        read_counts: dict[str, int] = {}

        for run in chosen:
            result = run["outcome"]
            found = run["fixture"]
            assert isinstance(result, dict) and isinstance(found, dict)
            label = f"{result['result']} {result.get('place', '')} {result.get('message', '')}".strip()
            outcomes[label] = outcomes.get(label, 0) + 1
            stale[str(found.get("stale"))] = stale.get(str(found.get("stale")), 0) + 1
            released[str(found.get("release_reason"))] = released.get(str(found.get("release_reason")), 0) + 1
            key = str(found.get("wm_allow_after_read"))
            wm_after_read[key] = wm_after_read.get(key, 0) + 1
            reads = run["reads"]

            if isinstance(reads, list):
                read_counts[str(len(reads))] = read_counts.get(str(len(reads)), 0) + 1

        report(f"counts {' / '.join(kind)}: {len(chosen)} runs; outcomes {outcomes}; first read after the next "
            f"pointer input stale {stale}; hold released by {released}; xfwm4 AllowEvents after that read "
            f"{wm_after_read}; condition reads in the held step {read_counts}")
