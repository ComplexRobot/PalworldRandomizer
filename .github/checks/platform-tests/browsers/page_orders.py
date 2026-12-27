import json


# The order that the test server gives the page about the contents of the tests or about the page itself, one at a time.
# The page asks for it several times a second and carries out each order once, by its number.
class PageOrders:
    # Holds no order.
    def __init__(self) -> None:
        self._number = 0
        self._text = ""

    # The text of the present order as the page reads it, empty without one.
    @property
    def text(self) -> str:
        return self._text

    # Gives the order to tell the state of the contents of the name, and first to put them into the one element that
    # shows and matches the selector when one is given, in a box that grows with its width if asked. Without a name, the
    # order is to tell the state of the page. Returns the number of the order.
    def give(self, name: str | None, selector: str | None, grows: bool = False) -> int:
        self._number += 1
        self._text = json.dumps({"Number": self._number, "Name": name, "Place": selector, "Grows": grows})
        return self._number

    # Takes the order back.
    def withdraw(self) -> None:
        self._text = ""
