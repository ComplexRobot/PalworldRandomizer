from abc import ABC, abstractmethod
from collections.abc import Mapping


# The processes of one browser. The app finds no data of an earlier start in it.
class BrowserProcesses(ABC):
    # Opens a window of the browser with one tab for each address, in their order. Chrome and Firefox select the first
    # one, and Safari the last one.
    @abstractmethod
    def start(self, *addresses: str) -> None:
        pass

    # Whether the browser runs.
    @abstractmethod
    def is_running(self) -> bool:
        pass

    # What the browser wrote since the start, by the name of the output or log.
    @abstractmethod
    def logs(self) -> Mapping[str, str]:
        pass

    # Closes every window of the browser. Does nothing when the browser was not started.
    @abstractmethod
    def stop(self) -> None:
        pass
