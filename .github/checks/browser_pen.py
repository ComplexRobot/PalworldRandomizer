# A pen as what drags or taps, for the browser checks.
from browser_page import LEFT_BUTTON


# A pen, which goes straight to each point.
class Pen:
    name = "a pen"

    # Draws on the page.
    def __init__(self, page):
        self._page = page
        self._point = None

    # Puts the pen on the point.
    def press(self, point):
        self._send("mouseMoved", point, False)
        self._send("mousePressed", point, True)
        self._point = point

    # Moves the pen to the point while it is down.
    def move(self, point):
        self._send("mouseMoved", point, True)
        self._point = point

    # Lifts the pen where it is.
    def release(self):
        self._send("mouseReleased", self._point, False)

    # Taps the point.
    def tap(self, point):
        self.press(point)
        self.release()

    # Sends the event at the point, with the pen down or not. The tip of a pen is the left button.
    def _send(self, kind, point, is_down):
        name, flag = LEFT_BUTTON
        self._page.send("Input.dispatchMouseEvent", {"type": kind, "x": point.left, "y": point.top, "button": name,
            "buttons": flag if is_down else 0, "clickCount": 1, "pointerType": "pen"})
