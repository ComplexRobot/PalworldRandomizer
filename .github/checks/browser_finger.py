# A finger as what drags a tab, for the browser checks.
from driver.point import Point

# How far a finger moves sideways before it goes on, in CSS pixels.
SIDEWAYS = 40


# A finger, which first goes sideways, because one that starts down scrolls a window that can.
class Finger:
    name = "a finger"

    # Drags on the page.
    def __init__(self, page):
        self._page = page
        self._point = None

    # The touch screen that the browser has during a drag.
    def screen(self):
        return self._page.touch_screen()

    # Puts the finger on the point and moves it sideways.
    def press(self, point):
        self._page.put_finger(point)
        self._point = point
        self.move(Point(point.left + SIDEWAYS, point.top))

    # Moves the finger to the point.
    def move(self, point):
        self._page.move_finger(self._point, point)
        self._point = point

    # Lifts the finger.
    def release(self):
        self._page.lift_finger()
