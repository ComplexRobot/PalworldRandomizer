from fakes.lost_requests import LostRequests
from macos.no_answer import NoAnswer


# The requests that a test sends to a macOS which loses the first ones. A lost request fails or has no effect.
class LostMacRequests(LostRequests):
    # Has a lost request fail with the message.
    def __init__(self, message: str) -> None:
        super().__init__()
        self.fails_when_lost = True
        self._message = message

    # Counts one more request, and returns whether it arrives, or fails with NoAnswer.
    def arrives(self) -> bool:
        arrived = super().arrives()

        if not arrived and self.fails_when_lost:
            raise NoAnswer(self._message)

        return arrived
