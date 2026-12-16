import time


# Elapsed real seconds and waiting.
class Clock:
    # Seconds since an arbitrary moment, never going back.
    def now(self) -> float:
        return time.monotonic()

    # Waits the seconds.
    def sleep(self, seconds: float) -> None:
        time.sleep(seconds)
