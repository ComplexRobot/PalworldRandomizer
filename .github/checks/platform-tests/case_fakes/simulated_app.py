from collections.abc import Callable, Mapping

from case_fakes.fault import Fault
from case_fakes.simulated_contents import SimulatedContents
from case_fakes.simulated_dates import SimulatedDates
from case_fakes.simulated_drop_target import SimulatedDropTarget
from case_fakes.simulated_keyboard import SimulatedKeyboard
from case_fakes.simulated_languages import SimulatedLanguages
from case_fakes.simulated_layout import SEARCH_NAME
from case_fakes.simulated_mouse import SimulatedMouse
from case_fakes.simulated_parts import SimulatedParts
from case_fakes.simulated_process import SimulatedProcess
from case_fakes.simulated_window import BOUNDS
from cases.contents_state import ContentsState
from cases.drag_kind import DragKind
from cases.target_profile import TargetProfile
from driver.app_process import AppProcess
from driver.app_window_reader import AppWindowReader
from driver.clock import Clock
from driver.control import Control
from driver.control_reader import ControlReader
from driver.input_device import InputDevice
from driver.key import Key
from driver.mouse_button import MouseButton
from driver.point import Point
from driver.rectangle import Rectangle
from driver.role import Role
from driver.window_state import WindowState


# The app as it is meant to behave, in one object that is all four services of a Target, and hands each call to the part
# of the app that it concerns: real input lands where the pointer is, keys go to the control with the focus unless a
# shortcut takes them, and every read reports the state at once. Each fault in faults changes one behavior. A late
# reaction waits on the clock.
class SimulatedApp(InputDevice, ControlReader, AppWindowReader, AppProcess):
    # Behaves as the app on the target of the profile.
    def __init__(self, profile: TargetProfile, clock: Clock, faults: frozenset[Fault]) -> None:
        self._profile = profile
        self._clock = clock
        self._faults = faults
        self._process = SimulatedProcess()
        self._reset(SimulatedLanguages(faults), SimulatedDates(faults))

    # Starts with one tab whose search box has the keys, the languages and the dates, the window in the foreground and
    # no input held.
    def _reset(self, languages: SimulatedLanguages, dates: SimulatedDates) -> None:
        system = self._profile.operating_system
        self._parts = SimulatedParts(self._profile, self._process, self._clock, languages, dates, self._faults)
        self._mouse = SimulatedMouse(self._parts, system, self._faults)
        self._keyboard = SimulatedKeyboard(self._parts, system, self._faults)
        self._drop_target = SimulatedDropTarget(self._parts, self._profile, self._faults)
        self.canceled_key = False

    # Calls the callback at each start of the app.
    def when_started(self, callback: Callable[[], None]) -> None:
        self._process.when_started(callback)

    # AppProcess: starts the app afresh.
    def start(self) -> None:
        self._reset(SimulatedLanguages(self._faults), SimulatedDates(self._faults))
        self._process.start()

    # Loads the page again, as the reload key of its browser does: the app starts afresh with the chosen language and
    # the settings about dates that it saved.
    def reload(self) -> None:
        self._reset(self._parts.languages.restarted(), self._parts.dates.restarted())

    # AppProcess: whether the app runs.
    def is_running(self) -> bool:
        return self._process.is_running

    # AppProcess: the errors the app reported.
    def new_errors(self) -> tuple[str, ...]:
        return self._process.errors

    # AppProcess: the app's output.
    def logs(self) -> Mapping[str, str]:
        return {"simulated app": f"{len(self._parts.tabs.entries)} entries"}

    # AppProcess: stops the app.
    def stop(self) -> None:
        self._process.stop()

    # ControlReader: the window's controls now, or the page of the opened address that replaced the app.
    def read_controls(self) -> Control:
        self._parts.tabs.catch_up()
        address = self._drop_target.opened_address

        if address is not None:
            return Control(Role.DOCUMENT, address, BOUNDS, children=(Control(Role.OTHER, address, BOUNDS),))

        return self._parts.layout().root

    # WindowReader: the window's state now.
    def read_window(self) -> WindowState:
        return self._parts.window.read_window()

    # AppWindowReader: whether the other window does not lie over the point.
    def takes_pointer_at(self, point: Point) -> bool:
        return self._parts.window.takes_pointer_at(point)

    # Opens another window over the area, which takes the foreground.
    def cover(self, area: Rectangle) -> None:
        self._parts.window.cover(area)

    # Closes the other window, which gives the foreground back.
    def uncover(self) -> None:
        self._parts.window.uncover()

    # Whether the page has the keyboard focus.
    @property
    def has_focus(self) -> bool:
        return self._parts.window.has_focus

    # Gives the keyboard focus away, as the page does when its browser opens or shows another of its own tabs.
    def lose_focus(self) -> None:
        self._parts.window.lose_focus()

    # Takes the value of the kind that a user drops at the point.
    def take_drop(self, kind: DragKind, value: str, point: Point) -> None:
        self._drop_target.take(kind, value, point)

    # Brings contents of the name into the page of the selected tab or into its panel, in a box that grows with its
    # width if asked.
    def bring_contents(self, name: str, grows: bool, is_in_panel: bool) -> None:
        self._parts.focus.selected.take_contents(SimulatedContents(name, grows, is_in_panel))

    # The state of the contents of the name, in whichever tab they are. It names the search box while no control has the
    # focus.
    def contents_state(self, name: str) -> ContentsState:
        tabs = self._parts.tabs.opened
        tab, contents = next((tab, tab.contents) for tab in tabs
            if tab.contents is not None and tab.contents.name == name)
        focused = next((control.name for control in self.read_controls().walk() if control.focused), SEARCH_NAME)
        is_page_shown = tab is self._parts.focus.selected or self._parts.docks.shows(tab, tabs)
        return ContentsState(is_page_shown and tab.shows_contents, contents.text, contents.selected, 0, contents.down,
            focused)

    # InputDevice: moves the pointer.
    def move_pointer(self, point: Point) -> None:
        self._mouse.move(point)

    # InputDevice: clicks count times where the pointer is.
    def click(self, button: MouseButton, count: int) -> None:
        self._mouse.click(button, count, Key.CONTROL in self._keyboard.held_modifiers)

    # InputDevice: presses the button where the pointer is.
    def press_button(self, button: MouseButton) -> None:
        self._mouse.press(button)

    # InputDevice: releases the button.
    def release_button(self, button: MouseButton) -> None:
        self._mouse.release()

    # InputDevice: turns the wheel where the pointer is.
    def turn_wheel(self, notches: int) -> None:
        self._mouse.turn_wheel(notches)

    # InputDevice: presses the key, and notes in canceled_key whether the app canceled the key's default action.
    def press_key(self, key: Key | str) -> None:
        self.canceled_key = self._keyboard.press(key)

    # InputDevice: releases the key.
    def release_key(self, key: Key | str) -> None:
        self._keyboard.release(key)

    # InputDevice: types the text into the focused text box.
    def type_text(self, text: str) -> None:
        self._keyboard.type_text(text)
