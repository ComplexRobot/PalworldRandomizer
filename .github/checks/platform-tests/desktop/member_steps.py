# The steps on the lists of the areas and the characters of the loaded game, which the tests of the desktop app and the
# checks of the installed browsers share. They need the made-up archive with a member for each group.
from cases.case_context import CaseContext
from cases.language_cases import FIRST_LANGUAGE, LANGUAGE, choose_language, open_language_list
from cases.locators import Locators
from cases.new_tab_page import RANDOMIZER_PAGE
from cases.scrolling import scroll_to_button
from desktop.randomizer_steps import open_category, require_switch
from driver.picture import Color
from driver.rectangle import Rectangle
from driver.session import Session
from made_up_game_files import NAMES, PAL

# The two categories with lists, a group of each, an area and the switch of a character, which has the name of the
# character in the language of the app and its symbol.
AREAS = "Area Selections"
CHARACTERS = "Possible Pal Spawns"
AREA_GROUP = "Overworld Pals"
CHARACTER_GROUP = "Pals"
AREA = "green_A"
CHARACTER, GERMAN_CHARACTER = (f"{NAMES[folder][0]}, {PAL}" for folder in ("en", "de"))

# How far right of the start of a group the icons of its rows end at most, in units of the screen.
ICON_ROOM = 64

# The least red and the most green and blue of the made-up icons on any screen. Nothing else in a row is so red.
LEAST_RED = 180
MOST_OTHERS = 90


# Opens the category of the page, waits for at most the seconds until the game is loaded, opens the group and requires
# the switch of the member on or off, as told.
def open_members(context: CaseContext, session: Session, category: str, group: str, member: str, is_on: bool,
    seconds: float) -> None:
    open_category(context, category)
    session.waits.wait_until(f"open {category!r}", f"one button {group!r}",
        lambda: Locators(session.read_controls()).buttons(group), lambda buttons: len(buttons) == 1, seconds)
    context.actions.click(scroll_to_button(context, group, title=RANDOMIZER_PAGE).bounds.center)
    require_switch(context, f"open {group!r}", member, is_on)


# Requires the open list to have the name of the character in another language of the app, and then the first one again.
def require_names(context: CaseContext) -> None:
    for language, member in ((LANGUAGE, GERMAN_CHARACTER), (FIRST_LANGUAGE, CHARACTER)):
        open_language_list(context)
        choose_language(context, language)
        require_switch(context, f"choose {language!r}", member, True)


# Requires the open row of the character to draw its icon.
def require_icon(context: CaseContext) -> None:
    step = "look for the icon"

    # The colors at the start of the row.
    def read() -> tuple[Color, ...]:
        locators = context.locators()
        group, row = locators.button(CHARACTER_GROUP).bounds, locators.switch(CHARACTER).bounds
        return context.picture(step, Rectangle(group.left, row.top, ICON_ROOM, row.height)).colors()

    context.wait(step, f"red at the start of the row {CHARACTER!r}", read, lambda colors: any(map(_is_red, colors)))


# Whether the color is that of the made-up icons.
def _is_red(color: Color) -> bool:
    red, green, blue = color
    return red >= LEAST_RED and max(green, blue) <= MOST_OTHERS
