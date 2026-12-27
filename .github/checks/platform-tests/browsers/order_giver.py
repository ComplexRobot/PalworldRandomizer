from abc import ABC, abstractmethod


# Gives the page orders about the contents of the tests or about the page itself, one at a time. The page carries out
# each order once and answers it with a report that names the number of the order.
class OrderGiver(ABC):
    # Orders the page to put contents of the name into the one element that shows and matches the selector, in a box
    # that grows with its width if asked. Returns the number of the order.
    @abstractmethod
    def order_put(self, name: str, selector: str, grows: bool) -> int:
        pass

    # Orders the page to tell the state of the contents of the name. Returns the number of the order.
    @abstractmethod
    def order_read(self, name: str) -> int:
        pass

    # Orders the page to tell its own state. Returns the number of the order.
    @abstractmethod
    def order_state(self) -> int:
        pass

    # Takes the present order back.
    @abstractmethod
    def withdraw(self) -> None:
        pass
