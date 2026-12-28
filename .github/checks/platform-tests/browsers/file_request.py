from datetime import UTC, datetime


# One request of the browser for a file, with the time at which it came and how it ended. The thread of the test server
# that answers it writes the end, and the evidence of a failed check reads it.
class FileRequest:
    # Notes the request for the file of the name as one that comes now and has no end yet.
    def __init__(self, name: str) -> None:
        self._name = name
        self._asked = _time_text()
        self._end = "no end yet"

    # Notes how the request ends now.
    def finish(self, how: str) -> None:
        self._end = f"{how} at {_time_text()}"

    # The request in words.
    def __str__(self) -> str:
        return f"{self._name}, asked for at {self._asked}: {self._end}"


# The present time of day in UTC with milliseconds, as GitHub writes it before each line of a log.
def _time_text() -> str:
    return f"{datetime.now(UTC).time().isoformat('milliseconds')}Z"
