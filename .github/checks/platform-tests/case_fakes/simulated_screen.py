from dataclasses import replace

from case_fakes.fault import Fault
from case_fakes.passing_input_device import PassingInputDevice
from cases.date_cases import WARNING
from cases.geometry import bottom, contains, grown, intersection
from driver.clock import Clock
from driver.control_reader import ControlReader
from driver.input_device import InputDevice
from driver.picture import COLOR_BYTES, Color, Picture
from driver.point import Point
from driver.rectangle import Rectangle

# The colors of the page and of a message with its border and its text.
PAGE = (22, 25, 29)
BOX = (37, 43, 51)
LINE = (70, 82, 95)
TEXT = (228, 232, 238)

# The size of a message, how far its text lies from its sides, and the height of the text.
MESSAGE_WIDTH = 200
MESSAGE_HEIGHT = 60
PADDING = 12
TEXT_HEIGHT = 10

# The seconds of rest after which the upper edge of a message moves or the matching fault closes or moves the message.
REST_SECONDS = 0.5

# How many pixels the upper edge of a message moves at rest, and the whole message with the matching fault.
SHORT_MOVE = 1
FAR_MOVE = 2


# The screen with the page of the simulated app. It draws the message of the warning alone, below the icon while the
# pointer is there. It learns from the input, which it passes on, where the pointer is.
class SimulatedScreen(PassingInputDevice):
    # Passes the input on to the device, reads the place of the icon from the app and measures time with the clock. The
    # faults change what the message does.
    def __init__(self, device: InputDevice, app: ControlReader, clock: Clock, faults: frozenset[Fault]) -> None:
        super().__init__(device)
        self._app = app
        self._clock = clock
        self._faults = faults
        self._pointer = Point(0, 0)
        self._moved_at = clock.now()

    # InputDevice: passes the move on.
    def move_pointer(self, point: Point) -> None:
        super().move_pointer(point)
        self._pointer = point
        self._moved_at = self._clock.now()

    # The picture of the area as it is now. The message shows only inside the window.
    def picture(self, area: Rectangle) -> Picture:
        width = int(area.width)
        content = bytearray(bytes(PAGE) * width * int(area.height))
        shown_area = intersection(area, self._app.read_controls().bounds)

        for part, color in self._message():
            shown = intersection(part, shown_area)
            row = bytes(color) * int(shown.width)

            for line in range(int(shown.top - area.top), int(bottom(shown) - area.top)):
                start = (line * width + int(shown.left - area.left)) * COLOR_BYTES
                content[start:start + len(row)] = row

        return Picture(area, bytes(content))

    # The parts of the open message with their colors, each over those before it, and none while it is closed. Of the
    # faults, one opens no message, one closes it while the pointer rests, one moves it then, one hides its lower half
    # behind the page, one makes it reach over the end of the window, and one moves its text down to its border.
    def _message(self) -> list[tuple[Rectangle, Color]]:
        icon = next((control.bounds for control in self._app.read_controls().walk() if control.name == WARNING), None)
        rests = self._clock.now() - self._moved_at > REST_SECONDS

        if (icon is None or not contains(icon, self._pointer) or Fault.POINTER_OPENS_NO_MESSAGE in self._faults
            or (rests and Fault.MESSAGE_CLOSES_AT_REST in self._faults)):
            return []

        height = bottom(self._app.read_controls().bounds) if Fault.WINDOW_CUTS_OFF_THE_MESSAGE in self._faults \
            else MESSAGE_HEIGHT
        opened = Rectangle(icon.left, bottom(icon), MESSAGE_WIDTH, height)
        box = self._at_rest(opened) if rests else opened
        inside = grown(box, -1)
        text_top = bottom(inside) - TEXT_HEIGHT if Fault.BOX_CUTS_OFF_THE_MESSAGE in self._faults \
            else box.top + PADDING
        text = Rectangle(box.left + PADDING, text_top, box.width - 2 * PADDING, TEXT_HEIGHT)
        cover = Rectangle(box.left, box.center.top, box.width, box.height / 2)
        covers = [(cover, PAGE)] if Fault.PAGE_CUTS_OFF_THE_MESSAGE in self._faults else []
        return [(box, LINE), (inside, BOX), (text, TEXT), *covers]

    # The box of a message after REST_SECONDS: with its upper edge further down, as Chrome on Windows can draw it, or
    # with the matching fault the whole box further down.
    def _at_rest(self, box: Rectangle) -> Rectangle:
        if Fault.MESSAGE_MOVES_AT_REST in self._faults:
            return replace(box, top=box.top + FAR_MOVE)

        return replace(box, top=box.top + SHORT_MOVE, height=box.height - SHORT_MOVE)
