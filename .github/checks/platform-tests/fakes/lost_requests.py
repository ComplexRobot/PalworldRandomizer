# The requests that a test sends to a system which loses the first ones.
class LostRequests:
    # Loses no request at first. The number of lost ones can be infinite.
    def __init__(self) -> None:
        self.lost: float = 0
        self.sent = 0

    # Counts one more request, and returns whether it arrives.
    def arrives(self) -> bool:
        self.sent += 1
        return self.sent > self.lost
