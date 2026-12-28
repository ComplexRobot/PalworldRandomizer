import json

from browsers.order_giver import OrderGiver
from browsers.order_kind import OrderKind
from browsers.order_source import OrderSource


# The order that the test server gives the page, one at a time. The page asks for it several times a second and carries
# out each order once, by its number.
class PageOrders(OrderGiver, OrderSource):
    # Holds no order.
    def __init__(self) -> None:
        self._number = 0
        self._text = ""

    # OrderSource: the text of the present order.
    @property
    def text(self) -> str:
        return self._text

    # OrderGiver: orders new contents.
    def order_put(self, name: str, selector: str, grows: bool) -> int:
        return self._give(OrderKind.PUT, Name=name, Selector=selector, Grows=grows)

    # OrderGiver: orders the state of contents.
    def order_read(self, name: str) -> int:
        return self._give(OrderKind.READ, Name=name)

    # OrderGiver: orders the state of the page.
    def order_state(self) -> int:
        return self._give(OrderKind.STATE)

    # OrderGiver: orders the state of a control.
    def order_control(self, name: str) -> int:
        return self._give(OrderKind.CONTROL, Name=name)

    # OrderGiver: orders a text in the storage.
    def order_save(self, name: str, text: str) -> int:
        return self._give(OrderKind.SAVE, Name=name, Text=text)

    # OrderGiver: takes the order back.
    def withdraw(self) -> None:
        self._text = ""

    # Makes the order of the kind with its fields the present one, and returns its number.
    def _give(self, kind: OrderKind, **fields: object) -> int:
        self._number += 1
        self._text = json.dumps({"Number": self._number, "Kind": kind.value, **fields})
        return self._number
