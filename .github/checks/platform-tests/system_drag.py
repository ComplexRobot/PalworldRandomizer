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
    def drop(self, kind: DragKind, value: str, app_window: Rectangle, end: Point) -> None:
        actions = InputActions(self._device, self._window_reader)

        with DragSource(kind, value, _corner(app_window, end), end) as source:
            start = source.start

            try:
                drag(actions, self._clock, start, end.left - start.left, end.top - start.top, 0,
                    DROP_REST_SECONDS, source.wait_until_taken_over)
            finally:
                actions.release_held()

            found = source.drag_end()

        if max(abs(found.left - end.left), abs(found.top - end.top)) > END_ERROR:
            raise StepFailure(f"drag {value!r} to {end}", "a drag that ends there", f"one that ended at {found}")


# The upper left corner of the window of a drag that ends at the point: over the lower left corner of the app window, or
# over its lower right corner when the window would cover the point.
def _corner(app_window: Rectangle, end: Point) -> Point:
    top = bottom(app_window) - INSET - SIZE
    left = app_window.left + INSET
    covers_end = contains(Rectangle(left, top, SIZE, SIZE), end)
    return Point(right(app_window) - INSET - SIZE if covers_end else left, top)
