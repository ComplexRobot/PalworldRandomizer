from abc import ABC, abstractmethod
from collections.abc import Mapping


# The processes of one browser that runs with a fresh profile from start to stop.
class BrowserProcesses(ABC):
    # Makes a fresh profile and starts the browser with one tab for each address, in their order. Chrome and
    # Firefox select the first one, and Safari the last one.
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

    # Ends every process of the browser and deletes the profile. Does nothing when the browser was not started.
    @abstractmethod
    def stop(self) -> None:
        pass
