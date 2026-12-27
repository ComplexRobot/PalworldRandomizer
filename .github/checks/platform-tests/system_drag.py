from cases.drag_kind import DragKind
from cases.foreign_drag import ForeignDrag
from cases.geometry import bottom, contains, right
from drag_source import SIZE, DragSource
from driver.clock import Clock
from driver.drag import drag
from driver.input_actions import InputActions
from driver.input_device import InputDevice
from driver.point import Point
from driver.rectangle import Rectangle
from driver.step_failure import StepFailure
from driver.window_reader import WindowReader

# The distance that keeps the window of the drag clear of the edges of the app window, the seconds for which the pointer
# rests before the drop, and the pixels by which the end of a drag may miss the place of the drop.
INSET = 20
DROP_REST_SECONDS = 0.5
END_ERROR = 1


# A drag with real input from the window of DragSource.
class SystemDrag(ForeignDrag):
    # Sends the input through the device, which must also reach the windows of other programs than the app, and waits on
    # the clock.
    def __init__(self, device: InputDevice, window_reader: WindowReader, clock: Clock) -> None:
        self._device = device
        self._window_reader = window_reader
        self._clock = clock

    # ForeignDrag: fails also when the drag ends more than END_ERROR away from the point. Leaves no button held.
    def drop(self, kind: DragKind, value: str, app_window: Rectangle, end: Point,
        jump_from: Point | None = None) -> None:
        actions = InputActions(self._device, self._window_reader)
        stop = end if jump_from is None else jump_from

        with DragSource(kind, value, _corner(app_window, stop, end), stop) as source:
            start = source.start

            try:
                drag(actions, self._clock, start, stop.left - start.left, stop.top - start.top, 0,
                    DROP_REST_SECONDS, source.wait_until_taken_over, None if jump_from is None else end)
            finally:
                actions.release_held()

            found = source.drag_end()

        if max(abs(found.left - end.left), abs(found.top - end.top)) > END_ERROR:
            raise StepFailure(f"drag {value!r} to {end}", "a drag that ends there", f"one that ended at {found}")


# The upper left corner of the window of a drag to the points: over the lower left corner of the app window, or over its
# lower right corner when the window would cover one of the points.
def _corner(app_window: Rectangle, *points: Point) -> Point:
    top = bottom(app_window) - INSET - SIZE
    left = app_window.left + INSET
    covers_any = any(contains(Rectangle(left, top, SIZE, SIZE), point) for point in points)
    return Point(right(app_window) - INSET - SIZE if covers_any else left, top)
