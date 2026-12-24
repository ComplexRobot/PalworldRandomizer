from collections.abc import Callable
from dataclasses import dataclass

from cases.foreign_drag import ForeignDrag
from cases.key_observer import KeyObserver
from cases.other_window import OtherWindow
from driver.session import Session


# What a system's driver supplies to the cases beside its Target, each None where the driver supplies none.
@dataclass(frozen=True)
class Supplies:
    other_window: OtherWindow | None = None
    key_observer: KeyObserver | None = None
    foreign_drag: ForeignDrag | None = None
    # Has the browser load the page of the session again, and returns once the app shows.
    reload: Callable[[Session], None] | None = None
