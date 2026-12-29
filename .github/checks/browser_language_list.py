# The language button and its list as the checks of several files use them, for the checks of the browser app.
from browser_app import MENU

# The language button.
LANGUAGE_BUTTON = "document.querySelector('#app button[aria-label=\"Language\"]')"

# The code of European Spanish, the second language of the list.
SPANISH_CODE = "es-ES"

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


# Chooses the language with the code in the list, also while the list is closed.
def choose_language(page, code):
    row = f"rows.find(row => row.querySelector('[lang={code}]') !== null)"
    page.value(f"(() => {{ {LANGUAGE_LIST} {row}.click(); }})()")
