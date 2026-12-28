from collections.abc import Mapping

from case_fakes.simulated_dates import TEXT_BOXES, SimulatedDates
from cases.date_cases import CLOCK_LABEL, FORMAT_LABEL, ORDER_LABEL, SEPARATOR_LABEL, WARNING
from driver.control import Control
from driver.point import Point
from driver.rectangle import Rectangle
from driver.role import Role

# The size of each control, with the width of the narrow dropdowns, how far the top of one row lies below that of the
# row before, and the size of the warning.
WIDTH = 200
NARROW_WIDTH = 140
HEIGHT = 30
DISTANCE = 40
WARNING_SIZE = 24

# How far each dropdown lies from the left end of the row that the three share, and its width.
DROPDOWNS = {ORDER_LABEL: (0, WIDTH), SEPARATOR_LABEL: (WIDTH, NARROW_WIDTH),
    CLOCK_LABEL: (WIDTH + NARROW_WIDTH, NARROW_WIDTH)}


# The controls of the dates on the Settings page of the simulated app: the dropdowns in one row, and below them the text
# boxes, each in a row of its own.
class SimulatedDatesLayout:
    # Lays the dates out from the point at their left and their top.
    def __init__(self, dates: SimulatedDates, start: Point) -> None:
        self._dates = dates
        self._start = start

    # The area of each dropdown, by its label.
    @property
    def dropdown_areas(self) -> Mapping[str, Rectangle]:
        return {label: Rectangle(self._start.left + left, self._start.top, width, HEIGHT)
            for label, (left, width) in DROPDOWNS.items()}

    # The dropdowns and the text boxes, with the warning beside the date format while the dates have one.
    @property
    def controls(self) -> tuple[Control, ...]:
        dates, left = self._dates, self._start.left
        open_label = None if dates.marked is None else dates.marked[0]
        dropdowns = tuple(Control(Role.COMBO_BOX, label, area, dates.chosen(label), focused=label == open_label,
            expanded=label == open_label) for label, area in self.dropdown_areas.items())
        boxes = tuple(Control(Role.TEXT_BOX, label, Rectangle(left, self._row_top(label), WIDTH, HEIGHT), text,
            focused=label == dates.focused) for label, text in dates.texts.items())
        warning = Control(Role.BUTTON, WARNING, Rectangle(left + WIDTH, self._row_top(FORMAT_LABEL), WARNING_SIZE,
            WARNING_SIZE))
        return (*dropdowns, *boxes, *((warning,) if dates.has_warning else ()))

    # The top of the row of the text box with the label.
    def _row_top(self, label: str) -> float:
        return self._start.top + (TEXT_BOXES.index(label) + 1) * DISTANCE
