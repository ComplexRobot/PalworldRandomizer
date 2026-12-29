from __future__ import annotations

from case_fakes.fault import Fault
from case_fakes.marked_place import marked_place
from case_fakes.setting_kind import SettingKind
from case_fakes.simulated_setting import FIRST_SCALE_MODE, SETTINGS
from cases.panel_cases import SPACE
from cases.randomizer_cases import (AUTO_RESTORE, CHOSEN_SCALE_MODE, LESS, LEVEL_CAP, MORE, OFF, ON,
    RARITY_WEIGHT)
from driver.key import Key

# How far a drag goes before it changes the number, and then for each step.
REACH = 8
STEP_WIDTH = 4

# The other value of a switch, and the steps of the keys that change a number.
TURNED = {ON: OFF, OFF: ON}
KEY_STEPS = {Key.UP: 1, Key.DOWN: -1}

# The choices of the dropdown in the order of its list.
SCALE_MODES = (FIRST_SCALE_MODE, CHOSEN_SCALE_MODE)


# The settings of the randomizer in the simulated app: their values, the control with the keys, the text of an entry
# that Enter has not taken, the selected text, the place of the press and the number before it while the mouse drags a
# number, the marked choice of the open dropdown, whether the saved settings are damaged and whether the message about
# them shows. The faults change what the settings do.
class SimulatedRandomizer:
    # Starts with the default values.
    def __init__(self, faults: frozenset[Fault]) -> None:
        self._faults = faults
        self._values = {name: setting.value for name, setting in SETTINGS.items()}
        self._entry: str | None = None
        self._drag: tuple[float, str] | None = None
        self._marked: str | None = None
        self.focused: str | None = None
        self.selected = ""
        self.is_damaged = False
        self.has_message = False

    # The settings after the app started again. Damaged ones give the default values, and so do those that the user
    # turned off, which leaves the switch off. The faults keep or forget the values and the switch.
    def restarted(self) -> SimulatedRandomizer:
        started = SimulatedRandomizer(self._faults)
        switch = self._values[AUTO_RESTORE]

        if self.is_damaged:
            started.has_message = Fault.DAMAGED_SETTINGS_SHOW_NO_MESSAGE not in self._faults
            keeps_values, keeps_switch = False, Fault.DAMAGED_SETTINGS_KEEP_THE_SWITCH_OFF in self._faults
        else:
            keeps_values = (Fault.RELOAD_FORGETS_THE_RANDOMIZER not in self._faults if switch == ON
                else Fault.AUTO_RESTORE_OFF_KEEPS_THE_VALUES in self._faults)
            keeps_switch = Fault.RELOAD_TURNS_AUTO_RESTORE_ON not in self._faults

        if keeps_values:
            started._values.update(self._values)

        started._values[AUTO_RESTORE] = switch if keeps_switch else ON
        return started

    # Damages the saved settings.
    def damage(self) -> None:
        self.is_damaged = True

    # Closes the message about damaged settings.
    def close_message(self) -> None:
        self.has_message = False

    # What the control of the name shows.
    def shown_value(self, name: str) -> str:
        return self._entry if name == self.focused and self._entry is not None else self._values[name]

    # The name that the button of the description has now.
    def button_name(self, name: str) -> str:
        return name if self._values[name] == OFF else name.replace(MORE, LESS, 1)

    # Whether the choices of the dropdown are open.
    @property
    def is_dropdown_open(self) -> bool:
        return self._marked is not None

    # Whether the setting is disabled, because the switch or the option that it needs is off.
    def is_disabled(self, name: str) -> bool:
        needed = SETTINGS[name].needed
        return needed is not None and (self._values[needed] == OFF
            or (needed == LEVEL_CAP and Fault.SWITCH_ENABLES_NO_LEVEL in self._faults))

    # Takes a press of the mouse on the control at the place from left to right. A number gets the keys, with its whole
    # text selected, and may be dragged. Every other press takes the keys away, as in Safari.
    def press(self, name: str | None, left: float) -> None:
        self._take_entry()

        if (name is None or SETTINGS[name].kind is not SettingKind.NUMBER
            or (self.is_disabled(name) and Fault.DISABLED_NUMBER_TAKES_A_DRAG not in self._faults)):
            self.focused = None
            return

        if name != self.focused:
            self.selected = self._values[name]

        self.focused = name
        self._drag = left, self._values[name]

    # Moves the pointer to the place, which changes a dragged number.
    def move(self, left: float) -> None:
        if (self._drag is None or self.focused is None or Fault.DRAG_LEAVES_THE_NUMBER in self._faults
            or abs(left - self._drag[0]) <= REACH):
            return

        start, before = self._drag
        self._values[self.focused] = str(int(before) + int((left - start) / STEP_WIDTH))
        self.selected = self._values[self.focused] if Fault.DRAG_SELECTS_THE_NUMBER in self._faults else ""

    # Ends a drag, and selects the number with the keys.
    def release(self) -> None:
        self._drag = None

        if self.focused is not None and Fault.RELEASE_SELECTS_NOTHING not in self._faults:
            self.selected = self._values[self.focused]

    # Clicks the control: turns a switch, chooses an option, opens a dropdown, or opens or cuts a description.
    def click(self, name: str) -> None:
        if self.is_disabled(name):
            return

        match SETTINGS[name].kind:
            case SettingKind.SWITCH if Fault.SWITCH_IGNORES_A_CLICK not in self._faults:
                self._turn(name)
            case SettingKind.OPTION if Fault.OPTION_IGNORES_A_CLICK not in self._faults:
                self._choose_option(name)
            case SettingKind.DROPDOWN:
                self._marked = self._values[name]
            case SettingKind.DESCRIPTION if self._description_fault(name) not in self._faults:
                self._turn(name)

    # The fault with which a click leaves the description as it is now.
    def _description_fault(self, name: str) -> Fault:
        return (Fault.CLICK_LEAVES_THE_DESCRIPTION_CUT if self._values[name] == OFF
            else Fault.CLICK_LEAVES_THE_DESCRIPTION_OPEN)

    # Types the text into the number with the keys, in the place of a selected text, else behind it.
    def type_text(self, text: str) -> None:
        if self.focused is not None and SETTINGS[self.focused].kind is SettingKind.NUMBER:
            self._entry = text if self.selected else self.shown_value(self.focused) + text
            self.selected = ""

    # Takes the key, with Shift held when is_back is set.
    def press_key(self, key: Key | str, is_back: bool) -> None:
        if key == Key.ESCAPE:
            self._take_back()
        elif key == Key.ENTER:
            self._take_choice()
            self._take_entry()
        elif key == Key.TAB:
            self._move_keys(-1 if is_back else 1)
        elif key in KEY_STEPS and self.focused is not None:
            self._step(self.focused, KEY_STEPS[key])
        elif key == SPACE and self.focused is not None and SETTINGS[self.focused].kind is SettingKind.SWITCH:
            if Fault.SPACE_LEAVES_THE_SWITCH not in self._faults:
                self._turn(self.focused)
        elif self._marked is not None and isinstance(key, str):
            self._marked = SCALE_MODES[marked_place(key, SCALE_MODES, SCALE_MODES.index(self._marked))]

    # Brings back the number from before the drag or the entry, unless the matching fault keeps the new one.
    def _take_back(self) -> None:
        if self._drag is not None and self.focused is not None:
            if Fault.ESCAPE_KEEPS_THE_DRAGGED_NUMBER not in self._faults:
                self._values[self.focused] = self._drag[1]

            self._drag = None
        elif Fault.ESCAPE_KEEPS_THE_TYPED_NUMBER in self._faults:
            self._take_entry()

        self._entry = None

    # Gives the number with the keys the typed one. One that is no number leaves the last one.
    def _take_entry(self) -> None:
        entry, self._entry = self._entry, None

        if entry is None or self.focused is None:
            return

        fault = Fault.WEIGHT_IGNORES_A_NUMBER if self.focused == RARITY_WEIGHT else Fault.ENTER_DROPS_THE_TYPED_NUMBER

        if (entry.isdigit() and fault not in self._faults) or (not entry.isdigit()
            and Fault.ENTER_TAKES_AN_ENTRY_THAT_IS_NO_NUMBER in self._faults):
            self._values[self.focused] = entry

    # Chooses the marked choice of the open dropdown and closes it.
    def _take_choice(self) -> None:
        if self._marked is not None and Fault.SCALE_MODE_IGNORES_A_CHOICE not in self._faults:
            self._values.update((name, self._marked) for name, setting in SETTINGS.items()
                if setting.kind is SettingKind.DROPDOWN)

        self._marked = None

    # Changes the number with the keys by the step, or chooses the option beside the one with the keys.
    def _step(self, name: str, step: int) -> None:
        kind = SETTINGS[name].kind

        if kind is SettingKind.NUMBER and Fault.ARROW_KEYS_LEAVE_THE_NUMBER not in self._faults:
            self._values[name] = str(int(self.shown_value(name)) + step)
            self._entry = None
        elif kind is SettingKind.OPTION and Fault.ARROW_KEYS_LEAVE_THE_OPTION not in self._faults:
            self._choose_option(next(option for option in self._options() if option != name))

    # Gives the switch or the description its other value.
    def _turn(self, name: str) -> None:
        self._values[name] = TURNED[self._values[name]]

    # Chooses the option, and no other one.
    def _choose_option(self, name: str) -> None:
        self._values.update((option, ON if option == name else OFF) for option in self._options())

    # The names of the options.
    def _options(self) -> list[str]:
        return [name for name, setting in SETTINGS.items() if setting.kind is SettingKind.OPTION]

    # Moves the keys by the step to another enabled control of the same category, and passes over the button of a
    # description when the matching fault is planted.
    def _move_keys(self, step: int) -> None:
        self._take_entry()

        if self.focused is None:
            return

        category = SETTINGS[self.focused].category
        names = [name for name, setting in SETTINGS.items() if setting.category == category
            and not self.is_disabled(name)
            and not (setting.kind is SettingKind.DESCRIPTION
                and Fault.TAB_KEY_LEAVES_OUT_THE_DESCRIPTION in self._faults)]
        self.focused = names[(names.index(self.focused) + step) % len(names)]
        self.selected = ""
