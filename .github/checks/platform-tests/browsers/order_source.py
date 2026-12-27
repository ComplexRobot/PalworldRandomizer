from abc import ABC, abstractmethod


# Where the test server gets the order that it gives the page.
class OrderSource(ABC):
    # The text of the present order as the page reads it, empty without one.
    @property
    @abstractmethod
    def text(self) -> str:
        pass
