from cases.drag_kind import DragKind
from cases.drag_look import NO_LOOK, DragLook
from cases.foreign_drag import ForeignDrag
from cases.geometry import bottom, contains, right
from drag_source import SIZE, DragSource
from driver.app_window_reader import AppWindowReader
from driver.clock import Clock
from driver.drag import drag
from driver.input_actions import InputActions
from driver.input_device import InputDevice
from driver.point import Point
from driver.rectangle import Rectangle
from driver.step_failure import StepFailure

# The distance that keeps the window of the drag clear of the edges of the app window, the seconds for which the pointer
# rests before the drop, and the pixels by which the end of a drag may miss the place of the drop.
INSET = 20
DROP_REST_SECONDS = 0.5
END_ERROR = 1


# A drag with real input from the window of DragSource.
class SystemDrag(ForeignDrag):
    # Sends the input through the device, which must also reach the windows of other programs than the app.
    def __init__(self, device: InputDevice, window_reader: AppWindowReader, clock: Clock) -> None:
        super().__init__(window_reader, clock)
        self._device = device

    # ForeignDrag: fails also when the drag ends more than END_ERROR away from the point, and before the drag when its
    # window would cover a place of the drag or of the look. Leaves no button held.
    def drop(self, kind: DragKind, value: str, app_window: Rectangle, end: Point,
        jump_from: Point | None = None, look: DragLook = NO_LOOK) -> None:
        actions = InputActions(self._device, self._window_reader)
        stop = end if jump_from is None else jump_from
        step = f"drag {value!r} to {end}"
        points = look.points | {stop, end}

        with DragSource(kind, value, _corner(step, app_window, stop, points), stop) as source:
            start = source.start

            try:
                drag(actions, self._clock, start, stop.left - start.left, stop.top - start.top, 0,
                    DROP_REST_SECONDS, source.wait_until_taken_over, None if jump_from is None else end,
                    look.check)
            finally:
                actions.release_held()

            found = source.drag_end()

            if max(abs(found.left - end.left), abs(found.top - end.top)) > END_ERROR:
                raise StepFailure(step, "a drag that ends there", f"one that ended at {found}")

            self._require_app_at(step, end)


# The upper left corner of the window of a drag, which leaves the points clear: over the lower left or the lower right
# corner of the app window. Of two such places, takes the one farther from the stop, where the first move of the drag
# ends, so that the pointer makes many of its steps over the app. After a step or two, the app may not know yet what the
# user drags. Fails the step when the window would cover one of the points at both places.
def _corner(step: str, app_window: Rectangle, stop: Point, points: frozenset[Point]) -> Point:
    top = bottom(app_window) - INSET - SIZE
    corners = [Point(left, top) for left in (app_window.left + INSET, right(app_window) - INSET - SIZE)]
    covered = [[point for point in points if contains(Rectangle(corner.left, corner.top, SIZE, SIZE), point)]
        for corner in corners]

    if all(covered):
        raise StepFailure(step, "a window of the drag that covers no place of the drag",
            f"one that covers {covered[0]} at the lower left corner of {app_window} and {covered[1]} at the right one")

    clear = (corner for corner, places in zip(corners, covered, strict=True) if not places)
    return max(clear, key=lambda corner: abs(corner.left + SIZE / 2 - stop.left))
