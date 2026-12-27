from abc import ABC, abstractmethod
from collections.abc import Mapping


# The app under test with every process the driver starts for it, such as a browser and its web server.
class AppProcess(ABC):
    # Starts the app and every process it needs.
    @abstractmethod
    def start(self) -> None:
        pass

    # Whether the app still runs.
    @abstractmethod
    def is_running(self) -> bool:
        pass

    # Every uncaught error the app reported since start, oldest first, such as a new entry in its error log or an
    # uncaught error in its page. Leaves out those that the target expects.
    @abstractmethod
    def new_errors(self) -> tuple[str, ...]:
        pass

    # The output of every process the driver started, by the name of the process.
    @abstractmethod
    def logs(self) -> Mapping[str, str]:
        pass

    # Stops every process the driver started. Does nothing for a process that already exited or never started.
    @abstractmethod
    def stop(self) -> None:
        pass
