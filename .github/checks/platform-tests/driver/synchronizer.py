from collections.abc import Callable

from driver.app_process import AppProcess
from driver.clock import Clock
from driver.step_failure import StepFailure
from driver.transient_error import TransientError

POLL_SECONDS = 0.03

# The seconds after the end of a hold in which a read can still succeed. A Mac's app has as long for one answer.
ANSWER_SECONDS = 5


# Runs check, if any, then reads, until accept takes the value read, and returns that value. Fails the step once
# limit_seconds of real time on the clock passed without it, naming the value last read. A read that fails its own step
# or with a TransientError counts as a read of a state that is not there yet. Pauses after each read for pause_seconds.
def wait_until[Value](clock: Clock, step: str, expected: str, read: Callable[[], Value],
    accept: Callable[[Value], bool], limit_seconds: float, check: Callable[[], None] = lambda: None,
    pause_seconds: float = POLL_SECONDS) -> Value:
    deadline = clock.now() + limit_seconds
    observed = "nothing"

    while True:
        check()

        try:
            value = read()
        except StepFailure as unreadable:
            observed = unreadable.observed
        except TransientError as unreadable:
            observed = f"{unreadable}"
        else:
            if accept(value):
                return value

            observed = repr(value)

        if clock.now() >= deadline:
            raise StepFailure(step, f"{expected} within {limit_seconds} seconds", observed)

        clock.sleep(pause_seconds)


# Waits for a state of the app in real seconds, and checks on each read that the app still runs with no uncaught
# error, except one for each text that the case expects in an error.
class Synchronizer:
    # Measures time with the clock and checks the app.
    def __init__(self, clock: Clock, app: AppProcess) -> None:
        self._clock = clock
        self._app = app
        self._expected: list[str] = []

    # Lets the app report one error with the text. A second one with it still fails a step, and so does its absence at
    # the end of the case.
    def expect_error(self, text: str) -> None:
        self._expected.append(text)

    # Waits until the app reported each expected error, for at most limit_seconds of real time.
    def wait_for_expected_errors(self, step: str, limit_seconds: float) -> None:
        self.wait_until(step, "each expected error", lambda: self._sort_errors()[1], lambda missing: not missing,
            limit_seconds)

    # Fails the step when the app did not report each expected error.
    def check_expected_errors(self, step: str) -> None:
        _, missing = self._sort_errors()

        if missing:
            raise StepFailure(step, "each expected error", f"no error with {' or '.join(map(repr, missing))}")

    # The errors that the app reported and the case does not expect, and the expected texts that no error holds yet.
    def _sort_errors(self) -> tuple[list[str], list[str]]:
        unexpected = []
        missing = list(self._expected)

        for error in self._app.new_errors():
            text = next((text for text in missing if text in error), None)

            if text is None:
                unexpected.append(error)
            else:
                missing.remove(text)

        return unexpected, missing

    # Fails the step when the app exited or reported an uncaught error since its start.
    def check_app(self, step: str) -> None:
        if not self._app.is_running():
            raise StepFailure(step, "the app still running", "the app exited")

        self.check_errors(step)

    # Fails the step when the app reported an uncaught error since its start that the case does not expect.
    def check_errors(self, step: str) -> None:
        errors, _ = self._sort_errors()

        if errors:
            raise StepFailure(step, "no uncaught error", f"{len(errors)} uncaught errors: " + " | ".join(errors))

    # Waits until the app exited, for at most limit_seconds of real time. Fails the step at the first uncaught error,
    # also one reported as it exits, and when the app still runs once the limit passed.
    def wait_for_exit(self, step: str, limit_seconds: float) -> None:
        deadline = self._clock.now() + limit_seconds

        while True:
            self.check_errors(step)

            if not self._app.is_running():
                self.check_errors(step)
                return

            if self._clock.now() >= deadline:
                raise StepFailure(step, f"the app exited within {limit_seconds} seconds", "the app still running")

            self._clock.sleep(POLL_SECONDS)

    # Reads until accept takes the value read and returns that value, and fails the step when the app exited or
    # reported an uncaught error before a read, as the function wait_until does with check_app as its check.
    def wait_until[Value](self, step: str, expected: str, read: Callable[[], Value],
        accept: Callable[[Value], bool], limit_seconds: float) -> Value:
        return wait_until(self._clock, step, expected, read, accept, limit_seconds, lambda: self.check_app(step))

    # Waits as wait_until does until two reads with pause_seconds between them give the same value, which accept
    # takes, and returns it.
    def wait_at_rest[Value](self, step: str, expected: str, read: Callable[[], Value],
        accept: Callable[[Value], bool], pause_seconds: float, limit_seconds: float) -> Value:
        # Both values.
        def read_twice() -> tuple[Value, Value]:
            before = read()
            self._clock.sleep(pause_seconds)
            return before, read()

        _, at_rest = self.wait_until(step, expected, read_twice,
            lambda values: values[0] == values[1] and accept(values[0]), limit_seconds)
        return at_rest

    # Reads until seconds of real time passed, the last read at or after that moment, and returns the last value.
    # Fails the step at the first value that accept does not take, and at the first read that fails its own step. Reads
    # again after a TransientError, and fails the step with it when no read succeeds until ANSWER_SECONDS later.
    def hold[Value](self, step: str, expected: str, read: Callable[[], Value], accept: Callable[[Value], bool],
        seconds: float) -> Value:
        deadline = self._clock.now() + seconds
        state = f"{expected} for {seconds} seconds"

        while True:
            self.check_app(step)

            try:
                value = read()
            except StepFailure as unreadable:
                raise StepFailure(step, state, f"{unreadable}") from unreadable
            except TransientError as unreadable:
                if self._clock.now() >= deadline + ANSWER_SECONDS:
                    raise StepFailure(step, state, f"{unreadable}") from unreadable
            else:
                if not accept(value):
                    raise StepFailure(step, state, repr(value))

                if self._clock.now() >= deadline:
                    return value

            self._clock.sleep(POLL_SECONDS)
