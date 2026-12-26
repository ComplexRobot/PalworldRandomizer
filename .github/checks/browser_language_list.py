# The language button and its list as the checks of several files use them, for the checks of the browser app.
from browser_app import MENU

# The language button, and the second row of its open list, Español under English, or undefined while no list is open.
LANGUAGE_BUTTON = "document.querySelector('#app button[aria-label=\"Language\"]')"
SECOND_LANGUAGE = f"{MENU}?.querySelectorAll('[role=\"menuitemradio\"]')[1]"

# The parts of the language list that an expression names.
LANGUAGE_LIST = f"""const button = {LANGUAGE_BUTTON};
    const list = document.getElementById(button.getAttribute('popovertarget'));
    const rows = [...list.querySelectorAll('[role="menuitemradio"]')];"""

# Whether the open language list lies below its button, and whether it keeps inside the left, the right and the bottom
# edge of the window.
LIST_IN_WINDOW = f"""(() => {{
    {LANGUAGE_LIST}
    const [place, box] = [button, list].map(element => element.getBoundingClientRect());
    return [box.top >= place.bottom, box.left >= 0, box.right <= innerWidth, box.bottom <= innerHeight];
}})()"""


# Opens the language list, saves a screenshot of it and chooses its second language.
def choose_second_language(page):
    page.click_element(LANGUAGE_BUTTON)
    page.wait_for(f"{SECOND_LANGUAGE}?.checkVisibility() ?? false", True)
    page.save_screenshot("Language-list")
    page.click_element(SECOND_LANGUAGE)
