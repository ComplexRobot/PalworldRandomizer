# The steps on the lists of the areas and the characters of the loaded game, which the tests of the desktop app and the
# checks of the installed browsers share. They need the made-up archive with a member for each group.
from collections.abc import Callable

from cases.case_context import CaseContext
from cases.dropdown import choose_in_dropdown
from cases.language_cases import FIRST_LANGUAGE, LANGUAGE, choose_language, open_language_list
from cases.locators import Locators
from cases.new_tab_page import RANDOMIZER_PAGE
from cases.scrolling import scroll_to, scroll_to_button
from desktop.randomizer_steps import open_category
from driver.control import Control
from driver.picture import Color
from driver.session import Session
from made_up_game_files import NAMES, NIGHT_PAL, PAL, word

# The two categories with lists, a group of each, an area and a character, whose tile has its name in the language of
# the app and its symbol.
AREAS = "Area Selections"
CHARACTERS = "Possible Pal Spawns"
AREA_GROUP = "Overworld Pals"
CHARACTER_GROUP = "Pals"
AREA = "green_A"
CHARACTER, GERMAN_CHARACTER = (f"{NAMES[folder][0]}, {PAL}" for folder in ("en", "de"))

# The order that the steps choose, the values of the filters that they include and exclude with what the app says before
# their names, and a character of the group that matches these. The other one does not. The group of the alphas has a
# match only as long as no value is excluded.
ORDER = "Order"
RARITY = "Rarity"
FILTERS = "Filters"
NOCTURNAL = "Nocturnal"
ALPHA = word("Alpha", "en")
ALPHA_GROUP = "Alpha Pals"
INCLUDED = "Showing"
EXCLUDED = "Hiding"
NO_CHOICE = "No filter for"
NIGHT_CHARACTER = NIGHT_PAL

# The least red and the most green and blue of the made-up icons on any screen. Nothing else in a tile is so red.
LEAST_RED = 180
MOST_OTHERS = 90


# Opens the category of the page, waits for at most the seconds until the game is loaded, opens the group and requires
# the member on or off, as told.
def open_members(context: CaseContext, session: Session, category: str, group: str, member: str, is_on: bool,
    seconds: float) -> None:
    open_category(context, category)
    session.waits.wait_until(f"open {category!r}", f"one button {group!r}",
        lambda: Locators(session.read_controls()).buttons(group), lambda buttons: len(buttons) == 1, seconds)
    context.actions.click(scroll_to_button(context, group, title=RANDOMIZER_PAGE).bounds.center)
    require_member(context, f"open {group!r}", member, is_on)


# Clicks the tile of the member, and requires that this turned it on or off as told.
def turn_member(context: CaseContext, member: str, is_on: bool) -> None:
    tile = scroll_to(context, "tile", member, lambda locators: locators.check_box(member), title=RANDOMIZER_PAGE)
    context.actions.click(tile.bounds.center)
    require_member(context, f"click {member!r}", member, is_on)


# Requires that the step left the member on or off, as told.
def require_member(context: CaseContext, step: str, member: str, is_on: bool) -> None:
    context.wait(step, f"the tile {member!r} {'on' if is_on else 'off'}",
        lambda: context.locators().check_box(member).selected, lambda selected: selected == is_on)


# Chooses the order by rarity, includes the nocturnal characters and excludes the alphas over the open list, and
# requires that only those show which match.
def filter_characters(context: CaseContext) -> None:
    choose_in_dropdown(context, ORDER, RARITY, lambda steps, label: _scroll_back(steps, "dropdown", label,
        lambda locators: locators.dropdown(label)))
    _press_button(context, FILTERS, f"{NO_CHOICE} {NOCTURNAL}")
    _press_button(context, f"{NO_CHOICE} {NOCTURNAL}", f"{INCLUDED} {NOCTURNAL}")
    context.wait(f"include {NOCTURNAL!r}", f"no tile {CHARACTER!r}, and the group {ALPHA_GROUP!r}",
        lambda: _count_matches(context), lambda counts: counts == (0, 1))
    _press_button(context, f"{NO_CHOICE} {ALPHA}", f"{INCLUDED} {ALPHA}")
    _press_button(context, f"{INCLUDED} {ALPHA}", f"{EXCLUDED} {ALPHA}")
    context.wait(f"exclude {ALPHA!r}", f"neither a tile {CHARACTER!r} nor the group {ALPHA_GROUP!r}",
        lambda: _count_matches(context), lambda counts: counts == (0, 0))


# How many tiles the character has that no filter of the steps matches, and how many buttons the group of the alphas.
def _count_matches(context: CaseContext) -> tuple[int, int]:
    locators = context.locators()
    return len(locators.named(CHARACTER)), len(locators.buttons(ALPHA_GROUP))


# Clicks the button with the name over the lists, and waits for the button with the other name.
def _press_button(context: CaseContext, name: str, next_name: str) -> None:
    button = _scroll_back(context, "button", name, lambda locators: locators.button(name))
    context.actions.click(button.bounds.center)
    context.wait(f"click {name!r}", f"one button {next_name!r}", lambda: context.locators().buttons(next_name),
        lambda buttons: len(buttons) == 1)


# Scrolls to the control over the lists, as scroll_to does, but also up to it.
def _scroll_back(context: CaseContext, kind: str, label: str, find: Callable[[Locators], Control]) -> Control:
    return scroll_to(context, kind, label, find, can_go_up=True, title=RANDOMIZER_PAGE)


# Requires the open list to have the name of the character in another language of the app, and then the first one again.
def require_names(context: CaseContext) -> None:
    for language, member in ((LANGUAGE, GERMAN_CHARACTER), (FIRST_LANGUAGE, CHARACTER)):
        open_language_list(context)
        choose_language(context, language)
        require_member(context, f"choose {language!r}", member, True)


# Requires the tile of the character to draw its icon.
def require_icon(context: CaseContext) -> None:
    step = "look for the icon"

    # The colors of the tile.
    def read() -> tuple[Color, ...]:
        return context.picture(step, context.locators().check_box(CHARACTER).bounds).colors()

    context.wait(step, f"red in the tile {CHARACTER!r}", read, lambda colors: any(map(_is_red, colors)))


# Whether the color is that of the made-up icons.
def _is_red(color: Color) -> bool:
    red, green, blue = color
    return red >= LEAST_RED and max(green, blue) <= MOST_OTHERS
