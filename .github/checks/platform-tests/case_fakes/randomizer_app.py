from dataclasses import replace

from case_fakes.fault import Fault
from case_fakes.keyboard_app import KeyboardApp
from case_fakes.simulated_contents import NOTCH_PIXELS
from case_fakes.simulated_dates import SimulatedDates
from case_fakes.simulated_languages import SimulatedLanguages
from case_fakes.simulated_layout import PAGES_TOP, SEARCH_BOX, SEARCH_NAME
from case_fakes.simulated_randomizer import SimulatedRandomizer
from case_fakes.simulated_setting import SETTINGS, SettingKind
from case_fakes.simulated_window import BOUNDS
from cases.control_state import ControlState
from cases.damaged_settings import DAMAGED_TITLE
from cases.geometry import bottom, contains
from cases.new_tab_page import RANDOMIZER_PAGE
from cases.randomizer_cases import (ADDITIONAL_SETTINGS, LEVEL_ADJUSTMENT, PROBABILITY, SETTINGS_ENTRY,
    UNREADABLE_FILE, UNREADABLE_TEXT)
from driver.app_data import CLOSE_MESSAGE
from driver.control import Control
from driver.key import Key
from driver.mouse_button import MouseButton
from driver.point import Point
from driver.rectangle import Rectangle
from driver.role import Role

# The places in the window of the button on the New Tab page, of the button that closes the message, and of the
# categories in their list.
PAGE_BUTTON = Rectangle(100, 190, 300, 30)
MESSAGE_BUTTON = Rectangle(700, 80, 30, 30)
CATEGORIES = {LEVEL_ADJUSTMENT: Rectangle(0, 100, 150, 30), PROBABILITY: Rectangle(0, 130, 150, 30),
    ADDITIONAL_SETTINGS: Rectangle(0, 160, 150, 30)}

# How far the controls of the settings are from the left side of the window, and their size.
SETTING_LEFT = 300
SETTING_WIDTH = 100
SETTING_HEIGHT = 30


# The simulated app with the page of the settings of the randomizer, which the user opens on the New Tab page of the
# only tab. While it shows, it takes the input that lands on it and every key. The first category shows no control that
# a case uses.
class RandomizerApp(KeyboardApp):
    # Starts with the page closed and the default values.
    def _reset(self, languages: SimulatedLanguages, dates: SimulatedDates) -> None:
        super()._reset(languages, dates)
        self._randomizer = SimulatedRandomizer(self._faults)
        self._is_open = False
        self._category = ""
        self._down = 0

    # Loads the page again with the settings that it saved. The app logs damaged ones.
    def reload(self) -> None:
        saved = self._randomizer
        super().reload()
        self._randomizer = saved.restarted()

        if saved.is_damaged:
            self._process.report(f"Error: {UNREADABLE_FILE}")

    # Puts the text into the entry of the storage. The app takes every text of a case for damage to the settings.
    def save_text(self, name: str, _text: str) -> None:
        if name == SETTINGS_ENTRY:
            self._randomizer.damage()

    # ControlReader: the controls of the app with the message about damaged settings, and with the button of the page or
    # the page itself.
    def read_controls(self) -> Control:
        root = super().read_controls()
        buttons = tuple(Control(Role.BUTTON, name, area) for name, area in self._buttons().items())
        texts = tuple(Control(Role.OTHER, text, BOUNDS) for text in (DAMAGED_TITLE, UNREADABLE_TEXT)
            if self._randomizer.has_message)

        if not self._is_open:
            return replace(root, children=(*root.children, *texts, *buttons))

        dropdowns = tuple(Control(Role.COMBO_BOX, name, area, self._randomizer.shown_value(name),
            expanded=self._randomizer.is_dropdown_open)
            for name, area in self._settings().items() if SETTINGS[name].kind is SettingKind.DROPDOWN)
        return replace(root, children=(root.children[0], *texts, *buttons, *dropdowns))

    # The state of the control of the name in the page, as the page itself tells it.
    def control_state(self, name: str) -> ControlState:
        if name == SEARCH_NAME and not self._is_open:
            text = self._parts.focus.selected.text
            return _state_at(SEARCH_BOX, ControlState(1, text, "", False, True, True, 0, 0, 0, 0, 0))

        randomizer = self._randomizer
        area = (self._buttons() | self._settings()).get(name)

        if area is None:
            return ControlState(0, "", randomizer.selected, False, False, False, 0, 0, 0, 0, BOUNDS.width)

        place = Rectangle(area.left - BOUNDS.left, area.top - BOUNDS.top, area.width, area.height)

        if name not in SETTINGS:
            return _state_at(place, ControlState(1, "", randomizer.selected, False, False, True, 0, 0, 0, 0, 0))

        is_reachable = place.top >= PAGES_TOP and bottom(place) <= BOUNDS.height
        return _state_at(place, ControlState(1, randomizer.shown_value(name), randomizer.selected,
            randomizer.is_disabled(name), name == randomizer.focused, is_reachable, 0, 0, 0, 0, 0))

    # InputDevice: clicks where the pointer is, on a button or a control of the page if one lies there.
    def click(self, button: MouseButton, count: int) -> None:
        name = self._name_at_pointer(self._buttons())

        if name == CLOSE_MESSAGE:
            self._randomizer.close_message()
        elif name == RANDOMIZER_PAGE:
            self._is_open = True
        elif name is not None:
            self._category = name
            self._down = 0
            self._randomizer.press(None, 0)
        elif self._is_open:
            self._click_setting()
        else:
            super().click(button, count)

    # InputDevice: presses the button where the pointer is, which can start the drag of a number.
    def press_button(self, button: MouseButton) -> None:
        if self._is_open:
            self._randomizer.press(self._name_at_pointer(self._settings()), self._mouse.place.left)
        else:
            super().press_button(button)

    # InputDevice: moves the pointer, and with it a dragged number.
    def move_pointer(self, point: Point) -> None:
        super().move_pointer(point)
        self._randomizer.move(point.left)

    # InputDevice: releases the button, which ends the drag of a number.
    def release_button(self, button: MouseButton) -> None:
        super().release_button(button)
        self._randomizer.release()

    # InputDevice: turns the wheel, which scrolls the page unless the matching fault is planted.
    def turn_wheel(self, notches: int) -> None:
        if not self._is_open:
            super().turn_wheel(notches)
        elif Fault.WHEEL_LEAVES_THE_RANDOMIZER not in self._faults:
            self._down += notches * NOTCH_PIXELS

    # InputDevice: presses the key, which goes to the page as well unless a chord of the app or the browser holds it.
    def press_key(self, key: Key | str) -> None:
        super().press_key(key)
        held = self._keyboard.held_modifiers

        if self._is_open and self.has_focus and not held & {Key.CONTROL, Key.COMMAND}:
            self._randomizer.press_key(key, Key.SHIFT in held)

    # InputDevice: types the text into the number with the keys.
    def type_text(self, text: str) -> None:
        super().type_text(text)

        if self._is_open and self.has_focus:
            self._randomizer.type_text(text)

    # Clicks the control under the pointer. A press on a number selects it.
    def _click_setting(self) -> None:
        name = self._name_at_pointer(self._settings())
        self._randomizer.press(name, self._mouse.place.left)
        self._randomizer.release()

        if name is not None:
            self._randomizer.click(name)

    # The buttons that show, by their names, with their places on the screen: that of the message, those of the
    # categories on the page, and that of the page on the New Tab page of the only tab while no menu covers it.
    def _buttons(self) -> dict[str, Rectangle]:
        parts = self._parts
        places = {CLOSE_MESSAGE: MESSAGE_BUTTON} if self._randomizer.has_message else {}

        if self._is_open:
            places |= CATEGORIES
        elif len(parts.tabs.entries) == 1 and parts.focus.selected.shows_new_tab_page and parts.menu.opened is None:
            places[RANDOMIZER_PAGE] = PAGE_BUTTON

        return {name: _on_screen(place) for name, place in places.items()}

    # The controls of the opened category by their names, with their places on the screen.
    def _settings(self) -> dict[str, Rectangle]:
        return {name: _on_screen(Rectangle(SETTING_LEFT, setting.top - self._down, SETTING_WIDTH, SETTING_HEIGHT))
            for name, setting in SETTINGS.items() if self._is_open and setting.category == self._category}

    # The name of the area under the pointer, or None without one and under another window.
    def _name_at_pointer(self, areas: dict[str, Rectangle]) -> str | None:
        return next((name for name, area in areas.items()
            if contains(area, self._mouse.place) and not self._mouse.is_covered), None)


# The area on the screen of the place in the window.
def _on_screen(place: Rectangle) -> Rectangle:
    return replace(place, left=BOUNDS.left + place.left, top=BOUNDS.top + place.top)


# The state with the place in the window and the width of the window.
def _state_at(place: Rectangle, state: ControlState) -> ControlState:
    return replace(state, left=place.left, top=place.top, width=place.width, height=place.height,
        page_width=BOUNDS.width)
