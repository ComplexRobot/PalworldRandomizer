from collections.abc import Iterable

from cases.key_delivery import KeyDelivery
from cases.key_press_record import KeyPressRecord


# The chord of each press with where it went.
def deliveries(presses: Iterable[KeyPressRecord]) -> list[tuple[str, KeyDelivery]]:
    return [(press.chord, press.delivery) for press in presses]
