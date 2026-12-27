from collections.abc import Callable

from driver.clock import Clock


# A clock whose time moves only when something sleeps on it or a test moves it.
class FakeClock(Clock):
    # Starts at 0 seconds.
    def __init__(self) -> None:
        self.seconds = 0.0
        self._due = 0.0
        self._actions: list[Callable[[], object]] = []

    # The seconds since the start.
    def now(self) -> float:
        return self.seconds

    # Moves the time on by the seconds, and runs the next action of act_at once its time has come.
    def sleep(self, seconds: float) -> None:
        self.seconds += seconds

        if self._actions and self.seconds >= self._due:
            self._actions.pop(0)()

    # Has the sleeps that reach or pass the time run the actions, each sleep one of them, in the place of those that an
    # earlier call left.
    def act_at(self, seconds: float, *actions: Callable[[], object]) -> None:
        self._due = seconds
        self._actions = list(actions)
