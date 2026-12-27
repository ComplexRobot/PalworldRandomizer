# The mouse as what drags a tab, for the browser checks.
import contextlib


# The mouse, which goes straight to each point.
class Mouse:
    name = "the mouse"

    # Drags on the page.
    def __init__(self, page):
        self._page = page
        self._point = None

    # The state of the browser during a drag, which the mouse leaves as it is.
    def screen(self):
        return contextlib.nullcontext()

    # Presses the left button at the point.
    def press(self, point):
        self._page.press(point)
        self._point = point

    # Moves to the point with the button down.
    def move(self, point):
        self._page.drag(point)
        self._point = point

    # Releases the button.
    def release(self):
        self._page.release(self._point)
