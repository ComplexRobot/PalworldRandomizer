from dataclasses import replace

from case_fakes.page_border_app import BORDER_WIDTH, PageBorderApp
from case_fakes.simulated_app import BOUNDS
from case_fakes.simulated_layout import PANEL_TOP
from cases.border_cases import PANEL
from cases.geometry import bottom
from driver.control import Control
from driver.mouse_button import MouseButton
from driver.rectangle import Rectangle
from driver.role import Role


# The simulated app with the panel of the Settings page and the border between this panel and the main part of the page.
# The border between two pages is that of PageBorderApp, which also follows the drag of both.
class BorderMovingApp(PageBorderApp):
    # ControlReader: the controls of the app, with the panel and its border, which share their name, among those of the
    # Settings page.
    def read_controls(self) -> Control:
        root = super().read_controls()
        border = self._panel_border()

        if border is None:
            return root

        panel = Rectangle(BOUNDS.left, border.top, border.left - BOUNDS.left, border.height)
        controls = [Control(Role.OTHER, PANEL, area) for area in (panel, border)]
        strip, page, *others = root.children
        return replace(root, children=(strip, replace(page, children=(*controls, *page.children)), *others))

    # InputDevice: presses the button, which takes hold of the border of the panel under the pointer.
    def press_button(self, button: MouseButton) -> None:
        super().press_button(button)
        tab = self._selected
        width = tab.settings_panel_width

        # Gives the panel the width at the distance from the one that it had at the press.
        def move(distance: float) -> None:
            tab.settings_panel_width = width + distance

        self._take_hold(button, self._panel_border(), move)

    # The area of the border beside the panel of the Settings page, or None while the selected tab shows another page.
    def _panel_border(self) -> Rectangle | None:
        if not self._selected.shows_settings:
            return None

        top = BOUNDS.top + PANEL_TOP
        end = BOUNDS.left + self._selected.settings_panel_width
        return Rectangle(end - BORDER_WIDTH, top, BORDER_WIDTH, bottom(BOUNDS) - top)
