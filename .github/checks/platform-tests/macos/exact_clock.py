from driver.clock import Clock


# A clock that stays awake while it waits, for a test that measures how quickly the app answers. A hosted Mac lets a
# short sleep last longer than told: in a trial of 2026-12-29, one of 0.01 s took 0.037 s in the median.
class ExactClock(Clock):
    # Waits the seconds, and lets the other threads of the test run meanwhile.
    def sleep(self, seconds: float) -> None:
        end = self.now() + seconds

        while self.now() < end:
            super().sleep(0)
