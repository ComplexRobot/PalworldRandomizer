from collections.abc import Mapping

from driver.app_process import AppProcess
from driver.driver_error import DriverError


# An app that runs from start to stop, notes both in the events, reports errors as its uncaught errors and output as
# its logs. A start fails with start_error when it is set.
class FakeAppProcess(AppProcess):
    # Notes in the events.
    def __init__(self, events: list[str]) -> None:
        self._events = events
        self.running = False
        self.errors: list[str] = []
        self.output = {"app": "started"}
        self.start_error: DriverError | None = None

    # Notes the start and runs, or fails with start_error.
    def start(self) -> None:
        self._events.append("start")

        if self.start_error is not None:
            raise self.start_error

        self.running = True

    # Whether the app runs.
    def is_running(self) -> bool:
        return self.running

    # The errors.
    def new_errors(self) -> tuple[str, ...]:
        return tuple(self.errors)

    # The output.
    def logs(self) -> Mapping[str, str]:
        return self.output

    # Notes the stop and stops running.
    def stop(self) -> None:
        self._events.append("stop")
        self.running = False
