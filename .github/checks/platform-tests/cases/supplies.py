from collections.abc import Callable
from dataclasses import dataclass

from cases.app_controls import AppControls
from cases.foreign_drag import ForeignDrag
from cases.key_observer import KeyObserver
from cases.other_window import OtherWindow
from cases.page_contents import PageContents
from cases.page_storage import PageStorage
from driver.picture import Picture
from driver.rectangle import Rectangle
from driver.session import Session
from driver.step_failure import StepFailure


# What a system's driver supplies to the cases beside its Target, each None where the driver supplies none.
@dataclass(frozen=True)
class Supplies:
    other_window: OtherWindow | None = None
    key_observer: KeyObserver | None = None
    foreign_drag: ForeignDrag | None = None
    # Has the browser load the page of the session again, and returns once the app shows.
    reload: Callable[[Session], None] | None = None
    page_contents: PageContents | None = None
    # Takes a picture of the area of the screen.
    take_picture: Callable[[Rectangle], Picture] | None = None
    app_controls: AppControls | None = None
    page_storage: PageStorage | None = None


# What the driver supplies. Fails the step when that is None, naming what is missing.
def supplied[Supply](supply: Supply | None, step: str, name: str) -> Supply:
    if supply is None:
        raise StepFailure(step, f"{name} from the driver", "the driver supplies none")

    return supply
