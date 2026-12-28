# A finger as what drags a tab or a number and taps, for the browser checks.
from driver.point import Point

# How far a finger first moves sideways in a window that can scroll, in CSS pixels, because one that starts down scrolls
# the window.
SIDEWAYS = 40


# A finger, which goes to each point in small steps.
class Finger:
    name = "a finger"

    # Drags on the page. Each press also moves the finger sideways by the distance, or not at all for 0.
    def __init__(self, page, sideways=0):
        self._page = page
        self._sideways = sideways
        self._point = None

    # The touch screen that the browser has during a drag.
    def screen(self):
        return self._page.touch_screen()

    # Puts the finger on the point and then moves it sideways by the distance unless that is 0.
    def press(self, point):
        self._page.put_finger(point)
        self._point = point

        if self._sideways:
            self.move(Point(point.left + self._sideways, point.top))

    # Moves the finger to the point.
    def move(self, point):
        self._page.move_finger(self._point, point)
        self._point = point

    # Lifts the finger.
    def release(self):
        self._page.lift_finger()

    # Taps the point.
    def tap(self, point):
        self._page.tap(point)
