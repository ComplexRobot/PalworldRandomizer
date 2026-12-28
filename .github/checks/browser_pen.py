# A pen as what drags or taps, for the browser checks.


# A pen, which goes straight to each point.
class Pen:
    # Draws on the page.
    def __init__(self, page):
        self._page = page

    # Puts the pen on the point.
    def press(self, point):
        self._send("mouseMoved", point, 0)
        self._send("mousePressed", point, 1)

    # Moves the pen to the point while it is down.
    def move(self, point):
        self._send("mouseMoved", point, 1)

    # Lifts the pen at the point.
    def release(self, point):
        self._send("mouseReleased", point, 0)

    # Sends the event at the point with the flags of the buttons that are down. The tip of a pen is the left button.
    def _send(self, kind, point, down):
        self._page.send("Input.dispatchMouseEvent", {"type": kind, "x": point.left, "y": point.top, "button": "left",
            "buttons": down, "clickCount": 1, "pointerType": "pen"})
