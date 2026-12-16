from driver.clock import Clock


# A clock whose time moves only when something sleeps on it or a test moves it.
class FakeClock(Clock):
    # Starts at 0 seconds.
    def __init__(self) -> None:
        self.seconds = 0.0

    # The seconds since the start.
    def now(self) -> float:
        return self.seconds

    # Moves the time on by the seconds.
    def sleep(self, seconds: float) -> None:
        self.seconds += seconds
