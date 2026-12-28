from collections.abc import Callable


# The process of the simulated app: whether it runs, the errors that it reported since its start, and what each start
# calls.
class SimulatedProcess:
    # Waits for its first start.
    def __init__(self) -> None:
        self.is_running = False
        self._errors: list[str] = []
        self._start_callbacks: list[Callable[[], None]] = []

    # The errors since the last start.
    @property
    def errors(self) -> tuple[str, ...]:
        return tuple(self._errors)

    # Calls the callback at each start.
    def when_started(self, callback: Callable[[], None]) -> None:
        self._start_callbacks.append(callback)

    # Starts with no error.
    def start(self) -> None:
        self._errors = []
        self.is_running = True

        for callback in self._start_callbacks:
            callback()

    # Ends.
    def stop(self) -> None:
        self.is_running = False

    # Notes the uncaught error.
    def report(self, error: str) -> None:
        self._errors.append(error)
