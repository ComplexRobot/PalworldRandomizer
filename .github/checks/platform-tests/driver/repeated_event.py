from collections.abc import Callable
from math import inf

from driver.clock import Clock


# An event that a driver sends to the system and that does no harm when it comes twice. The system can lose one, so a
# driver that waits for the effect asks for the event again after each read that does not show the effect yet.
class RepeatedEvent:
    # Sends the event with send, and again no sooner than pause_seconds on the clock after the last time.
    def __init__(self, clock: Clock, send: Callable[[], None], pause_seconds: float) -> None:
        self._clock = clock
        self._send = send
        self._pause_seconds = pause_seconds
        self._sent = -inf

    # Sends the event, the first time at once. Does nothing while the pause since the last time still runs, which gives
    # an event that did arrive the time to take effect. A send that failed starts the pause too.
    def send(self) -> None:
        now = self._clock.now()

        if now - self._sent >= self._pause_seconds:
            self._sent = now
            self._send()

    # A read for a wait. It returns the state that read gives, and sends the event when accept does not take that state.
    def repeating_read[Value](self, read: Callable[[], Value], accept: Callable[[Value], bool]) -> Callable[[], Value]:
        # Reads the state once.
        def read_and_send() -> Value:
            value = read()

            if not accept(value):
                self.send()

            return value

        return read_and_send
