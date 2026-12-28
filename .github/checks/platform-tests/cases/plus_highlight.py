from collections.abc import Callable

from cases.case_context import STEP_LIMIT_SECONDS
from cases.locators import Locators
from driver.picture import Picture
from driver.rectangle import Rectangle
from driver.session import Session

# Takes a picture of the area of the screen, as take_picture of screen_picture.py does.
type TakePicture = Callable[[Rectangle], Picture]

# The places across the New tab button, from 0 to 1, at which the ring of a highlighted one lies and at which only its
# background does. A button that is not highlighted has one color at both, also under the pointer.
RING, BACKGROUND = 0.025, 0.15


# Waits until the New tab button is highlighted in the pictures of the screen or no longer is.
def wait_for_highlight(session: Session, take_picture: TakePicture, step: str, highlighted: bool) -> None:
    session.waits.wait_until(step, f"a New tab button that is {'' if highlighted else 'not '}highlighted",
        lambda: _is_ringed(take_picture(Locators(session.read_controls()).strip().plus.bounds)),
        lambda ringed: ringed == highlighted, STEP_LIMIT_SECONDS)


# Whether the New tab button in the picture has a ring in another color than its background.
def _is_ringed(picture: Picture) -> bool:
    colors = picture.colors()
    middle_row = int(picture.area.height) // 2 * picture.width
    ring, background = (colors[middle_row + int(picture.width * place)] for place in (RING, BACKGROUND))
    return ring != background
