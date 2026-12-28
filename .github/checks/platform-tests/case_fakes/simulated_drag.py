from case_fakes.simulated_app import SimulatedApp
from cases.drag_kind import DragKind
from cases.drag_look import NO_LOOK, DragLook
from cases.foreign_drag import ForeignDrag
from driver.clock import Clock
from driver.point import Point
from driver.rectangle import Rectangle


# A drag from another program that ends over the simulated app.
class SimulatedDrag(ForeignDrag):
    # Drops on the app and waits on the clock.
    def __init__(self, app: SimulatedApp, clock: Clock) -> None:
        super().__init__(app, clock)
        self._app = app

    # ForeignDrag: looks and drops the value at once, wherever the pointer comes from. A window over the app takes the
    # drop.
    def drop(self, kind: DragKind, value: str, app_window: Rectangle, end: Point,
        jump_from: Point | None = None, look: DragLook = NO_LOOK) -> None:
        look.check()

        if self._app.takes_pointer_at(end):
            self._app.take_drop(kind, value, end)

        self._require_app_at(f"drag {value!r} to {end}", end)
