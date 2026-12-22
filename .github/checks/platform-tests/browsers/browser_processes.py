from abc import ABC, abstractmethod
from collections.abc import Mapping


# The processes of one browser that runs with a fresh profile from start to stop.
class BrowserProcesses(ABC):
    # Makes a fresh profile and starts the browser with the address in its one tab.
    @abstractmethod
    def start(self, address: str) -> None:
        pass

    # Opens the address in a new last tab of the running browser and selects that tab.
    @abstractmethod
    def open_tab(self, address: str) -> None:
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
