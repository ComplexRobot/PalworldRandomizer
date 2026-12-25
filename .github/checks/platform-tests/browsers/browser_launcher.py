from abc import ABC, abstractmethod
from collections.abc import Mapping


# Starts and stops one browser on one system, as a user has it: headed and with its normal toolbar. The app finds no
# data of an earlier start in it.
class BrowserLauncher(ABC):
    # Starts the browser with a blank tab first, the address in the last tab, which is selected, and one closed tab, and
    # returns once its window is in the foreground. The entries of KEPT_CHORDS hold in this state, and a key that the
    # page fails to cancel then leaves the page. Fails with DriverError when the browser does not start.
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

    # Closes every window of the browser. Does nothing when it does not run.
    @abstractmethod
    def close(self) -> None:
        pass
