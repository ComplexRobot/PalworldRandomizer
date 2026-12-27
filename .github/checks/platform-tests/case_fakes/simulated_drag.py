from case_fakes.simulated_app import SimulatedApp
from cases.drag_kind import DragKind
from cases.foreign_drag import ForeignDrag
from driver.point import Point
from driver.rectangle import Rectangle


# A drag from another program that ends over the simulated app.
class SimulatedDrag(ForeignDrag):
    # Drops on the app.
    def __init__(self, app: SimulatedApp) -> None:
        self._app = app

    # ForeignDrag: drops the value at once, wherever the pointer comes from.
    def drop(self, kind: DragKind, value: str, app_window: Rectangle, end: Point,
        jump_from: Point | None = None) -> None:
        self._app.take_drop(kind, value, end)
