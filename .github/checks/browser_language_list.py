# The language button and its list, for the checks of the browser app.
from browser_app import MENU

# The language button.
LANGUAGE_BUTTON = "document.querySelector('#app button[aria-label=\"Language\"]')"


# The row at the place in the open list, counted from 0, or undefined while no list is open.
def language_row(place):
    return f"{MENU}?.querySelectorAll('[role=\"menuitemradio\"]')[{place}]"


# Opens the language list, saves a screenshot of it and chooses its second language, European Spanish.
def choose_second_language(page):
    second = language_row(1)
    page.click_element(LANGUAGE_BUTTON)
    page.wait_for(f"{second}?.checkVisibility() ?? false", True)
    page.save_screenshot("Language-list")
    page.click_element(second)
