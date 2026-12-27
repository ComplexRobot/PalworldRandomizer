from dataclasses import dataclass, replace

from case_fakes.fault import Fault
from case_fakes.page_border_app import BORDER_WIDTH, PageBorderApp
from case_fakes.region import Region
from case_fakes.region_kind import RegionKind
from case_fakes.simulated_app import BOUNDS
from case_fakes.simulated_layout import PANEL_TOP
from case_fakes.simulated_tab import SimulatedTab
from cases.border_cases import PANEL
from cases.geometry import bottom, contains
from driver.control import Control
from driver.key import Key
from driver.mouse_button import MouseButton
from driver.point import Point
from driver.rectangle import Rectangle
from driver.role import Role


# The panel at the left of the Settings page, by its width up to the end of the border beside it, and the drag of this
# border: where the pointer pressed it and how wide the panel was then, or None while no drag lasts.
@dataclass(eq=False)
class BorderedPanel:
    width: float = 160
    drag: tuple[float, float] | None = None

    # The area of the border.
    @property
    def border(self) -> Rectangle:
        top = BOUNDS.top + PANEL_TOP
        return Rectangle(BOUNDS.left + self.width - BORDER_WIDTH, top, BORDER_WIDTH, bottom(BOUNDS) - top)

    # The controls of the panel and its border, which share their name.
    def controls(self) -> tuple[Control, ...]:
        border = self.border
        panel = Rectangle(BOUNDS.left, border.top, border.left - BOUNDS.left, border.height)
        return Control(Role.OTHER, PANEL, panel), Control(Role.OTHER, PANEL, border)


# The simulated app with the Settings page, which the settings button shows until a tab is selected, and with the drag
# of the border between the panel and the main part of this page. The border between two pages is that of PageBorderApp.
class BorderMovingApp(PageBorderApp):
    # Starts without the Settings page.
    def _reset(self) -> None:
        super()._reset()
        self._settings: BorderedPanel | None = None

    # ControlReader: the controls of the app, with the panel and its border among those of the Settings page.
    def read_controls(self) -> Control:
        root = super().read_controls()

        if self._settings is None:
            return root

        strip, page = root.children
        return replace(root, children=(strip, replace(page, children=(*self._settings.controls(), *page.children))))

    # InputDevice: moves the pointer, and a dragged border as far as the pointer went since its press.
    def move_pointer(self, point: Point) -> None:
        super().move_pointer(point)
        settings = self._settings

        if (settings is not None and settings.drag is not None
            and Fault.BORDER_DRAG_MOVES_NOTHING not in self._faults):
            start, width = settings.drag
            settings.width = width + point.left - start

    # InputDevice: presses the button, which takes hold of the border under the pointer.
    def press_button(self, button: MouseButton) -> None:
        super().press_button(button)
        settings = self._settings

        if (settings is not None and button == MouseButton.LEFT and not self._covered()
            and contains(settings.border, self._pointer)):
            settings.drag = (self._pointer.left, settings.width)

    # InputDevice: releases the button, which ends the drag of the border.
    def release_button(self, button: MouseButton) -> None:
        super().release_button(button)

        if self._settings is not None and Fault.BORDER_DRAG_SURVIVES_THE_RELEASE not in self._faults:
            self._settings.drag = None

    # InputDevice: presses the key, which ends the drag of the border and brings its place back when it is Escape.
    def press_key(self, key: Key | str) -> None:
        super().press_key(key)
        settings = self._settings

        if settings is None or settings.drag is None or key != Key.ESCAPE or not self.has_focus:
            return

        if Fault.ESCAPE_LEAVES_THE_BORDER_WHERE_IT_IS not in self._faults:
            _, settings.width = settings.drag

        if Fault.BORDER_DRAG_SURVIVES_ESCAPE not in self._faults:
            settings.drag = None

    # Acts on a left click on the region, which shows the Settings page when it is the settings button.
    def _left_click(self, region: Region) -> None:
        super()._left_click(region)

        if region.kind == RegionKind.SETTINGS_BUTTON:
            self._settings = BorderedPanel()

    # Selects the tab, whose page takes the place of the Settings page.
    def _select(self, tab: SimulatedTab) -> None:
        super()._select(tab)
        self._settings = None
