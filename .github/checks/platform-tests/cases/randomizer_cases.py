from cases.browser import Browser
from cases.case import Case
from cases.case_context import CaseContext
from cases.damaged_settings import DAMAGED_SETTINGS, DAMAGED_TITLE, RANDOMIZER_DEFAULTS
from cases.new_tab_page import RANDOMIZER_PAGE
from cases.panel_cases import SPACE
from cases.randomizer_page import RandomizerPage
from driver.app_data import CLOSE_MESSAGE, RANDOMIZER_FILE, SETTINGS_FOLDER
from driver.control import Control
from driver.key import Key
from driver.point import Point

# The categories that the cases open.
PROBABILITY = "Probability"
LEVEL_ADJUSTMENT = "Level Adjustment"
ADDITIONAL_SETTINGS = "Additional Settings"

# A setting, the name of its number, which the cases drag, and that of another number, which they type. Both numbers are
# FIRST_LEVEL at a first start.
OVERWORLD_LEVEL = "Overworld"
DRAGGED_LEVEL = f"{OVERWORLD_LEVEL} (%)"
TYPED_LEVEL = "Dungeon (%)"
FIRST_LEVEL = "100"

# The switch of the level cap and its level, which is disabled while the switch is off, as it is at a first start.
LEVEL_CAP = "Level Cap"
CAP_LEVEL = "Level Cap: Level"
FIRST_CAP_LEVEL = "80"

# A dropdown, its choice at a first start, and another one, with whose first letter no other choice begins.
SCALE_MODE = "Scale Mode"
FIRST_SCALE_MODE = "Full"
CHOSEN_SCALE_MODE = "Random"

# The two options for the weights, of which the second one is chosen at a first start, and a number of each, which is
# disabled while the other option is chosen.
RANDOM_WEIGHTS = "Random Weight Range"
LEAST_WEIGHT = "Random Weight Range: Minimum"
RARITY_WEIGHTS = "Rarity-Based Weights"
RARITY_WEIGHT = "Weight Of Each Rarity: Rarity 1"

# The words before the name of a setting in the name of the button of its long description, while the description is cut
# and while it shows whole. The names of the button of the first option and of that of the first level, which also has
# the other one.
MORE = "Show more"
LESS = "Show less"
WEIGHTS_BUTTON = f"{MORE} {RANDOM_WEIGHTS}"
CUT_LEVEL = f"{MORE} {OVERWORLD_LEVEL}"
WHOLE_LEVEL = f"{LESS} {OVERWORLD_LEVEL}"

# The switch that chooses whether a start brings the changed values back.
AUTO_RESTORE = "Auto-Restore Settings"

# The values of a switch and of an option.
ON = "On"
OFF = "Off"

# The numbers that the cases type, the one after a press of Up, and a letter, which makes an entry no number.
TYPED_NUMBER = "250"
NEXT_NUMBER = "251"
TYPED_WEIGHT = "75"
DIGIT = "7"
LETTER = "x"

# How far the cases drag a number, in units of the screen.
DRAG_DISTANCE = 60

# The entry of the storage with the settings, and the text of the message about damaged ones, with whose start the entry
# in the error log begins too.
SETTINGS_ENTRY = f"{SETTINGS_FOLDER}{RANDOMIZER_FILE}"
DAMAGED_RANDOMIZER_FILE = f"{RANDOMIZER_FILE} could not be read."
DAMAGED_RANDOMIZER_TEXT = f"{DAMAGED_RANDOMIZER_FILE} {RANDOMIZER_DEFAULTS}"
MESSAGE_TEXTS = (DAMAGED_TITLE, DAMAGED_RANDOMIZER_TEXT)

# The names of the cases.
CONTROLS_CASE_NAME = "Drags, keys and clicks change each kind of setting, but no disabled one"
SAVING_CASE_NAME = "A reload keeps the changed settings unless Auto-Restore Settings is off"
DESCRIPTION_CASE_NAME = "A click on its button shows a whole description, and one on the text cuts it again"


# The user changes a number by a drag, another one by the keys, and one control of each other kind.
def each_kind_of_setting_changes(context: CaseContext) -> None:
    page = _open_levels(context)
    _drag_a_number(context, page)
    _type_a_number(context, page)
    _turn_a_switch(context, page)
    page.choose(SCALE_MODE, CHOSEN_SCALE_MODE)
    page.click(PROBABILITY)
    _choose_an_option(context, page)
    page.type_number(RARITY_WEIGHT, TYPED_WEIGHT)


# Opens the page, and its category LEVEL_ADJUSTMENT.
def _open_levels(context: CaseContext) -> RandomizerPage:
    page = RandomizerPage.open(context)
    page.click(LEVEL_ADJUSTMENT)
    return page


# A drag to the right changes the number, which stays after the release. Escape brings it back during a drag to the
# left, and it stays there while the button is still held and after its release. No text is selected while the button is
# down, and the whole number after each release, so that a typed number replaces it.
def _drag_a_number(context: CaseContext, page: RandomizerPage) -> None:
    start = page.reach(DRAGGED_LEVEL)
    dragged = _drag(context, page, start, DRAG_DISTANCE, FIRST_LEVEL)
    context.actions.release()
    _hold_released(page, "release the dragged number", dragged)
    _drag(context, page, start, -DRAG_DISTANCE, dragged)
    context.actions.press_keys(Key.ESCAPE)
    page.wait("press Escape during the drag", DRAGGED_LEVEL, f"with {dragged!r} and no selected text",
        lambda state: (state.value, state.selected) == (dragged, ""))
    context.actions.move(start)
    context.actions.release()
    _hold_released(page, "release the number after Escape", dragged)
    context.actions.type_text(TYPED_NUMBER)
    context.actions.press_keys(Key.ENTER)
    page.wait_value(f"type {TYPED_NUMBER!r} after the drag and press Enter", DRAGGED_LEVEL, TYPED_NUMBER)


# Waits until the step left the dragged number with the value, all of which is selected, and requires that it stays so.
def _hold_released(page: RandomizerPage, step: str, value: str) -> None:
    page.settle(step, DRAGGED_LEVEL, f"with {value!r}, all of it selected",
        lambda state: (state.value, state.selected) == (value, value))


# Presses the number at the start and moves the pointer across by the distance, with the button held. Requires another
# number than the one before and no selected text, and returns that number.
def _drag(context: CaseContext, page: RandomizerPage, start: Point, distance: float, before: str) -> str:
    context.actions.press(start)
    context.actions.move(Point(start.left + distance, start.top))
    dragged = page.wait(f"drag the number by {distance}", DRAGGED_LEVEL,
        f"with another number than {before!r} and no selected text",
        lambda state: state.value != before and state.selected == "")
    return dragged.value


# Enter takes a typed number, and the keys Up and Down change it by one. An entry that is no number gives the last
# number at Enter, and Escape brings the number back during an entry.
def _type_a_number(context: CaseContext, page: RandomizerPage) -> None:
    page.type_number(TYPED_LEVEL, TYPED_NUMBER)

    for key, number in ((Key.UP, NEXT_NUMBER), (Key.DOWN, TYPED_NUMBER)):
        context.actions.press_keys(key)
        page.wait_value(f"press {key.value}", TYPED_LEVEL, number)

    for text, key in ((LETTER, Key.ENTER), (DIGIT, Key.ESCAPE)):
        context.actions.type_text(text)
        page.wait(f"type {text!r}", TYPED_LEVEL, f"with {text!r} in its text",
            lambda state, text=text: text in state.value)
        context.actions.press_keys(key)
        page.wait_value(f"type {text!r} and press {key.value}", TYPED_LEVEL, TYPED_NUMBER)


# The level does not react while its switch is off. A click on the switch turns it on, which enables the level, and the
# space bar turns it off again. The Tab key brings the keys to the switch, because Safari gives them to none at a click.
def _turn_a_switch(context: CaseContext, page: RandomizerPage) -> None:
    level = page.reach(CAP_LEVEL)
    _wait_disabled(page, "open the page", CAP_LEVEL)
    context.actions.press(level)
    context.actions.move(Point(level.left + DRAG_DISTANCE, level.top))
    context.actions.release()
    context.actions.type_text(DIGIT)
    page.hold("drag the disabled number and type", CAP_LEVEL, f"disabled with {FIRST_CAP_LEVEL!r}",
        lambda state: (state.disabled, state.value) == (True, FIRST_CAP_LEVEL))
    _click_switch(page, LEVEL_CAP, ON)
    page.wait(f"click {LEVEL_CAP!r}", CAP_LEVEL, "enabled", lambda state: not state.disabled)
    _go_from_number(context, page, CAP_LEVEL, LEVEL_CAP)
    context.actions.press_keys(SPACE)
    step = "press the space bar"
    page.wait_value(step, LEVEL_CAP, OFF)
    _wait_disabled(page, step, CAP_LEVEL)


# Clicks the switch, and waits until it has the value.
def _click_switch(page: RandomizerPage, name: str, value: str) -> None:
    page.click(name)
    page.wait_value(f"click {name!r}", name, value)


# Waits until the step left the control disabled.
def _wait_disabled(page: RandomizerPage, step: str, name: str) -> None:
    page.wait(step, name, "disabled", lambda state: state.disabled)


# Waits until the step left the control with the keys.
def _wait_for_keys(page: RandomizerPage, step: str, name: str) -> None:
    page.wait(step, name, "with the keys", lambda state: state.focused)


# A click chooses the first option in place of the second one, and Down then the second one again. On the way back from
# the number to the option, the keys stop at the button of the description.
def _choose_an_option(context: CaseContext, page: RandomizerPage) -> None:
    page.click(RANDOM_WEIGHTS)
    _wait_for_option(page, f"click {RANDOM_WEIGHTS!r}", RANDOM_WEIGHTS, RARITY_WEIGHTS)
    _go_from_number(context, page, LEAST_WEIGHT, WEIGHTS_BUTTON, Key.SHIFT)
    _press_tab(context, page, WEIGHTS_BUTTON, RANDOM_WEIGHTS, Key.SHIFT)
    context.actions.press_keys(Key.DOWN)
    _wait_for_option(page, "press Down", RARITY_WEIGHTS, RANDOM_WEIGHTS)


# Waits until the step left the one option chosen and the other one not.
def _wait_for_option(page: RandomizerPage, step: str, chosen: str, other: str) -> None:
    page.wait_value(step, chosen, ON)
    page.wait_value(step, other, OFF)


# Clicks the number, which takes the keys in every browser, and brings them to the control beside it with the Tab key
# and the given modifiers.
def _go_from_number(context: CaseContext, page: RandomizerPage, number: str, control: str, *modifiers: Key) -> None:
    page.click(number)
    _wait_for_keys(page, f"click {number!r}", number)
    _press_tab(context, page, number, control, *modifiers)


# Brings the keys from the one control to the other one with the Tab key and the given modifiers. Safari goes to a
# switch, an option or a button only while Option is held.
def _press_tab(context: CaseContext, page: RandomizerPage, start: str, control: str, *modifiers: Key) -> None:
    option = (Key.ALT,) if context.profile.browser is Browser.SAFARI else ()
    context.actions.press_keys(*modifiers, *option, Key.TAB)
    _wait_for_keys(page, f"press Tab in {start!r}", control)


# The changed values are there after a reload. Once the user turned Auto-Restore Settings off, a reload gives the
# default values and the switch stays off. After damage to the saved settings, a reload tells the user of it and gives
# the default values, that of the switch among them.
def reload_keeps_the_changed_settings(context: CaseContext) -> None:
    page = _open_levels(context)
    page.type_number(DRAGGED_LEVEL, TYPED_NUMBER)
    _click_switch(page, LEVEL_CAP, ON)
    context.reload()
    page = _require_values(context, "reload the page", TYPED_NUMBER, ON)
    page.click(ADDITIONAL_SETTINGS)
    _click_switch(page, AUTO_RESTORE, OFF)
    context.reload()
    step = "reload the page without its values"
    page = _require_values(context, step, FIRST_LEVEL, OFF)
    page.click(ADDITIONAL_SETTINGS)
    page.wait_value(step, AUTO_RESTORE, OFF)
    _damage_the_settings(context)
    step = "reload the page with damaged settings"
    page = _require_values(context, step, FIRST_LEVEL, OFF)
    page.click(ADDITIONAL_SETTINGS)
    page.wait_value(step, AUTO_RESTORE, ON)


# Opens the page after the step, and requires the values of the number and of the switch that the case changed.
def _require_values(context: CaseContext, step: str, level: str, cap: str) -> RandomizerPage:
    page = _open_levels(context)
    page.wait_value(step, DRAGGED_LEVEL, level)
    page.wait_value(step, LEVEL_CAP, cap)
    return page


# Damages the saved settings and loads the page again. Requires the message about them, and closes it, because it could
# lie over a button.
def _damage_the_settings(context: CaseContext) -> None:
    step = "damage the saved settings and reload the page"
    context.page_storage(step).save_text(SETTINGS_ENTRY, DAMAGED_SETTINGS)
    context.expect_error(DAMAGED_RANDOMIZER_FILE)
    context.reload()
    context.wait(step, f"a message {DAMAGED_RANDOMIZER_TEXT!r}", lambda: _message(context),
        lambda texts: len(texts) == len(MESSAGE_TEXTS))
    context.click_button("look for the button of the message", CLOSE_MESSAGE)
    context.wait("close the message", "no message", lambda: _message(context), lambda texts: not texts)


# The title and the text of the message, each only while it shows.
def _message(context: CaseContext) -> list[str]:
    locators = context.locators()
    return [text for text in MESSAGE_TEXTS if locators.named(text)]


# A click on the button of a cut description shows the whole one. The button then lies invisible around the text and
# takes no press, so that a click in its middle hits the text, which cuts the description again.
def clicks_open_and_cut_a_description(context: CaseContext) -> None:
    for name in (RANDOMIZER_PAGE, LEVEL_ADJUSTMENT):
        context.click_button(f"look for {name!r}", name)

    _click_description(context, "click the button", CUT_LEVEL, WHOLE_LEVEL)
    _click_description(context, "click the text", WHOLE_LEVEL, CUT_LEVEL)


# Clicks the middle of the button that has the one name, once it is at rest, and requires that it then has the other
# one.
def _click_description(context: CaseContext, step: str, before: str, after: str) -> None:
    button, = context.wait_at_rest(f"look for {before!r}", f"one button {before!r}",
        lambda: context.locators().buttons(CUT_LEVEL, WHOLE_LEVEL), lambda buttons: _names(buttons) == [before])
    context.actions.click(button.bounds.center)
    context.settle(step, f"one button {after!r}", lambda: _names(context.locators().buttons(CUT_LEVEL, WHOLE_LEVEL)),
        lambda names: names == [after])


# The names of the controls.
def _names(controls: list[Control]) -> list[str]:
    return [control.name for control in controls]


# The cases of the settings of the randomizer. The driver of the desktop app does not read the controls from the page,
# so only the case of a description is the same on every target.
RANDOMIZER_CASES = (
    Case(CONTROLS_CASE_NAME, each_kind_of_setting_changes, needs_page_orders=True),
    Case(SAVING_CASE_NAME, reload_keeps_the_changed_settings, needs_page_orders=True),
    Case(DESCRIPTION_CASE_NAME, clicks_open_and_cut_a_description),
)
