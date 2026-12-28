from __future__ import annotations

from collections.abc import Callable

from cases.app_controls import AppControls
from cases.case_context import CaseContext
from cases.control_state import ControlState
from cases.dropdown import choose_in_dropdown
from cases.new_tab_page import RANDOMIZER_PAGE
from cases.scrolling import WHEEL_DISTANCE
from driver.control import Control
from driver.key import Key
from driver.point import Point
from driver.rectangle import Rectangle

# Whether a step takes the state of a control.
type Accept = Callable[[ControlState], bool]


# The page Pal Spawn Randomizer Settings, whose controls go by their names for a screen reader. The page itself tells
# their state, because the systems do not tell all of it.
class RandomizerPage:
    # Takes the area of the page on the screen, how many units of the screen a CSS pixel has, and the point of the
    # screen at which the window of the page starts.
    def __init__(self, context: CaseContext, controls: AppControls, area: Rectangle, scale: float,
        start: Point) -> None:
        self._context = context
        self._controls = controls
        self._area = area
        self._scale = scale
        self._start = start

    # Opens the page from the New Tab page. The search box, whose place both the system and the page tell, gives the
    # place of the page on the screen, because the area of a page can begin behind the bars of its browser.
    @classmethod
    def open(cls, context: CaseContext) -> RandomizerPage:
        controls = context.app_controls(f"open {RANDOMIZER_PAGE!r}")
        locators = context.locators()
        area = locators.window_area()
        search_box = locators.search_box()
        state = controls.read(search_box.name)
        scale = area.width / state.page_width
        middle = search_box.bounds.center
        start = Point(middle.left - state.center.left * scale, middle.top - state.center.top * scale)
        context.click_button("look for the button of the page", RANDOMIZER_PAGE)
        return cls(context, controls, area, scale, start)

    # Waits until the step left one control of the name, in the state that expected puts into words, and returns it.
    def wait(self, step: str, name: str, expected: str, accept: Accept) -> ControlState:
        return self._context.wait(step, *self._one_control(name, expected, accept))

    # Waits until the step left the control with the value.
    def wait_value(self, step: str, name: str, value: str) -> None:
        self.wait(step, name, f"with {value!r}", lambda state: state.value == value)

    # Requires the control to keep the state that expected puts into words.
    def hold(self, step: str, name: str, expected: str, accept: Accept) -> None:
        self._context.hold(step, *self._one_control(name, expected, accept))

    # Waits as wait does, and then requires the control to keep the state.
    def settle(self, step: str, name: str, expected: str, accept: Accept) -> None:
        self._context.settle(step, *self._one_control(name, expected, accept))

    # Turns the wheel until the whole control shows with nothing over it, and returns its middle on the screen, once
    # the page is at rest. The category must show the control or begin above it.
    def reach(self, name: str) -> Point:
        step = f"scroll to {name!r}"
        state = self._at_rest(step, name)

        while not state.reachable:
            top = state.top
            beside = self._point(state.left - WHEEL_DISTANCE, state.top)
            self._context.actions.turn_wheel(Point(beside.left, self._area.center.top), 1)
            self.wait(step, name, "in reach, or further up than before",
                lambda now, top=top: now.reachable or now.top < top)
            state = self._at_rest(step, name)

        return self._point(state.center.left, state.center.top)

    # Clicks the middle of the control.
    def click(self, name: str) -> None:
        self._context.actions.click(self.reach(name))

    # Chooses the choice in the dropdown, as choose_in_dropdown does.
    def choose(self, name: str, choice: str) -> None:
        choose_in_dropdown(self._context, name, choice, self._scroll_to_dropdown)

    # Clicks the number, which selects the old one, types the new one and presses Enter.
    def type_number(self, name: str, number: str) -> None:
        self.click(name)
        self.wait(f"click {name!r}", name, "with the keys, its whole number selected",
            lambda state: state.focused and state.selected == state.value)
        self._context.actions.type_text(number)
        self._context.actions.press_keys(Key.ENTER)
        self.wait_value(f"type {number!r} and press Enter", name, number)

    # Turns the wheel as reach does, and returns the dropdown as the system reports it.
    def _scroll_to_dropdown(self, context: CaseContext, name: str) -> Control:
        self.reach(name)
        return context.wait(f"scroll to {name!r}", f"the dropdown {name!r}", lambda: context.locators().dropdown(name),
            lambda _: True)

    # The state of the control once it is at rest.
    def _at_rest(self, step: str, name: str) -> ControlState:
        return self._context.wait_at_rest(step, *self._one_control(name, "at rest", lambda _: True))

    # What a step of the context takes to look at the one control of the name: the state that it expects in words, the
    # read, and the condition, which only exactly one control can meet.
    def _one_control(self, name: str, expected: str,
        accept: Accept) -> tuple[str, Callable[[], ControlState], Accept]:
        return (f"{name!r} {expected}", lambda: self._controls.read(name),
            lambda state: state.count == 1 and accept(state))

    # The point of the screen at the distances from the left and the upper edge of the window of the page.
    def _point(self, left: float, top: float) -> Point:
        return Point(self._start.left + left * self._scale, self._start.top + top * self._scale)
