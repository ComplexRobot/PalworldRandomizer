from collections.abc import Callable
from contextlib import ExitStack
from types import TracebackType
from typing import Self, TextIO

from driver.clock import Clock
from driver.control import Control
from driver.control_left_error import ControlLeftError
from driver.evidence_recorder import EvidenceRecorder
from driver.input_actions import InputActions
from driver.step_failure import StepFailure
from driver.synchronizer import Synchronizer
from driver.target import Target
from driver.window_state import WindowState

END_STEP = "the end of the case"
READS = 5


# One case's run on one target, used in a with statement. Entering starts the app. Leaving requires the app still
# running with no uncaught error, or, after expect_clean_exit, the app exited with none, prints the evidence of any
# failure while the app still runs, then releases held input, runs the case's own cleanups in reverse order and stops
# the app, each also when one before it failed. The failure itself goes on to the caller.
class Session:
    # Runs the case named case_name on the target, measures time with the clock and prints evidence to the output.
    def __init__(self, case_name: str, target: Target, clock: Clock, output: TextIO) -> None:
        self._case_name = case_name
        self._target = target
        self._recorder = EvidenceRecorder(target, output)
        self._cleanups = ExitStack()
        self._actions = InputActions(target.input_device, target.window_reader)
        self._waits = Synchronizer(clock, target.app)
        self._exit_expected = False

    # The input the case sends.
    @property
    def actions(self) -> InputActions:
        return self._actions

    # The waits of the case.
    @property
    def waits(self) -> Synchronizer:
        return self._waits

    # Starts the app. When the start fails, prints the evidence and stops the app again.
    def __enter__(self) -> Self:
        with ExitStack() as started:
            started.callback(self._target.app.stop)

            try:
                self._target.app.start()
            except Exception as failure:
                self._recorder.report(self._case_name, failure)
                raise

            self._cleanups.push(started.pop_all())

        return self

    # Checks the end of a case that raised nothing, prints the evidence of a failure and cleans up.
    def __exit__(self, kind: type[BaseException] | None, failure: BaseException | None,
        traceback: TracebackType | None) -> None:
        with self._cleanups:
            self._cleanups.callback(self._actions.release_held)

            if isinstance(failure, Exception):
                self._recorder.report(self._case_name, failure)

            if failure is None:
                self._check_end()

    # Runs the callback when the case ends, before the cleanups added earlier.
    def defer(self, callback: Callable[[], object]) -> None:
        self._cleanups.callback(callback)

    # Returns the app window's controls. Fails when the window holds no control, so that an empty read never passes.
    def read_controls(self) -> Control:
        root = self._read_whole_tree()

        if not root.children:
            raise StepFailure("read the controls", "at least one control in the app window", "no control")

        return root

    # Reads the controls again, up to READS times in all, when one of them left the window during the read, as those of
    # a page do when another page takes its place.
    def _read_whole_tree(self) -> Control:
        for _ in range(READS - 1):
            try:
                return self._target.control_reader.read_controls()
            except ControlLeftError:
                continue

        return self._target.control_reader.read_controls()

    # Returns the app window's state.
    def read_window(self) -> WindowState:
        return self._target.window_reader.read_window()

    # Waits until the app exited with no uncaught error, for at most limit_seconds, as the step of the case that ends
    # the app on purpose, such as a click on its Close button. The case's end then requires the app exited, with no
    # uncaught error, in place of still running.
    def expect_clean_exit(self, step: str, limit_seconds: float) -> None:
        self._waits.wait_for_exit(step, limit_seconds)
        self._exit_expected = True

    # Fails the case when, by its end, the app reported an uncaught error, or exited without expect_clean_exit, and
    # prints the evidence.
    def _check_end(self) -> None:
        try:
            if self._exit_expected:
                self._waits.check_errors(END_STEP)
            else:
                self._waits.check_app(END_STEP)
        except StepFailure as failure:
            self._recorder.report(self._case_name, failure)
            raise
