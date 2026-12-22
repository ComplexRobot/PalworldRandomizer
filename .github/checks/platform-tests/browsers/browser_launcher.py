from abc import ABC, abstractmethod
from collections.abc import Mapping


# Starts and stops one browser on one system, as a user has it: headed, with its normal toolbar and a fresh profile.
class BrowserLauncher(ABC):
    # Starts the browser with the address in the selected tab and returns once its window is in the foreground. Fails
    # with DriverError when the browser does not start.
    @abstractmethod
    def open(self, address: str) -> None:
        pass

    # Whether the browser still runs.
    @abstractmethod
    def is_running(self) -> bool:
        pass

    # The output of every process of the browser, by the name of the process.
    @abstractmethod
    def logs(self) -> Mapping[str, str]:
        pass

    # Ends every process of the browser and deletes its profile. Does nothing when it does not run.
    @abstractmethod
    def close(self) -> None:
        pass
