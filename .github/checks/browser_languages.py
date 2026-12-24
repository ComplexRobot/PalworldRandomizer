# The checks of the language button, its list and the settings button in a real browser, for browser_subpath.py. They
# run on a started page with one tab, whose buttons they use by the real mouse and keyboard of the browser.
import json

# The seconds to wait for the page to show a state.
STATE_SECONDS = 20

# A height of the page with room for every row of the language list, and one without.
HIGH_PAGE = 1200
LOW_PAGE = 200

# The modifier flag of the Shift key.
SHIFT = 8

# The language button, and the second row of its open list, Español under English.
LANGUAGE_BUTTON = "document.querySelector('#app button[aria-label=\"Language\"]')"
SECOND_LANGUAGE = "document.querySelectorAll('[role=\"menu\"]:popover-open [role=\"menuitemradio\"]')[1]"

# The page area, whose middle lies outside the open list.
PAGE_AREA = "document.querySelector('.page-area')"

# The parts of the language list that the expressions below name.
LANGUAGE_LIST = f"""const button = {LANGUAGE_BUTTON};
    const list = document.getElementById(button.getAttribute('popovertarget'));
    const rows = [...list.querySelectorAll('[role="menuitemradio"]')];"""

# The state of the language list: whether it is open, the place of the row with the keyboard focus, whether the button
# has the focus, and the place of the row with the check mark.
LIST_STATE = f"""(() => {{
    {LANGUAGE_LIST}
    return [list.matches(':popover-open'), rows.indexOf(document.activeElement), document.activeElement === button,
        rows.findIndex(row => row.ariaChecked === 'true')];
}})()"""

# The key presses of the language list case, from the closed list with the focus on its button: the key, its modifier
# flags and the state of the list after it. They walk the list, leave it with Escape and choose the second language.
LIST_KEY_PRESSES = [("Space", 0, [True, 0, False, 0]), ("ArrowDown", 0, [True, 1, False, 0]),
    ("Tab", 0, [True, 2, False, 0]), ("Tab", SHIFT, [True, 1, False, 0]), ("Escape", 0, [False, -1, True, 0]),
    ("Enter", 0, [True, 0, False, 0]), ("ArrowDown", 0, [True, 1, False, 0]), ("Enter", 0, [False, -1, True, 1])]

# The layout of the open language list: whether it lies below its button, ends at the button's right edge, lies in the
# page and shows the picture of a flag in every row, and whether it scrolls.
LIST_LAYOUT = f"""(() => {{
    {LANGUAGE_LIST}
    const [place, box] = [button, list].map(element => element.getBoundingClientRect());
    const flags = rows.map(row => row.querySelector('img'));
    return [box.top >= place.bottom, Math.abs(box.right - place.right) < 1, box.bottom <= innerHeight,
        flags.length > 1 && flags.every(flag => flag.naturalWidth > 0 && flag.clientWidth > 0),
        list.scrollHeight > list.clientHeight];
}})()"""

# The file name of the flag that the language button shows, or null while its picture is not loaded, and the names of
# the flags of English and of the second language.
BUTTON_FLAG = (f"(flag => flag?.naturalWidth > 0 ? flag.src.split('/').pop() : null)"
    f"({LANGUAGE_BUTTON}?.querySelector('img'))")
FIRST_FLAG = "US.png"
SECOND_FLAG = "ES.png"

# What the language button draws: whether its flag has its picture and a width, the text of its chevron, whether the
# chevron has a width, and whether the list is open.
BUTTON_LOOK = f"""(() => {{
    {LANGUAGE_LIST}
    const [flag, chevron] = [button.querySelector('img'), button.querySelector('.symbol')];
    const [flagWidth, chevronWidth] = [flag, chevron].map(part => part.getBoundingClientRect().width);
    return [flag.naturalWidth > 0 && flagWidth > 0, chevron.textContent, chevronWidth > 0,
        list.matches(':popover-open')];
}})()"""
CHEVRON = "\uF2A3"

# The key of the settings in local storage, the titles and texts of the toasts, and those of the one about settings that
# the app could not read.
SETTINGS_KEY = json.dumps("Palworld-Randomizer/Config/Setup.json")
TOAST_TEXTS = "[...document.querySelectorAll('.toast-title, .toast-text')].map(part => part.textContent)"
DAMAGED_SETTINGS_TEXTS = ["Settings could not be read",
    "Setup.json could not be read. Its settings start with their default values."]

# How many tabs the strip holds and the title of the selected one.
TABS = ("[document.querySelectorAll('[role=\"tab\"]').length, "
    "document.querySelector('[role=\"tab\"][aria-selected=\"true\"] .tab-title').textContent]")


# Opens the language list, saves a screenshot of it and chooses its second language. Gives what the page does not show
# of these, or None when it shows both.
def choose_second_language(page):
    if not page.click_element(LANGUAGE_BUTTON, STATE_SECONDS):
        return "the language button"

    if not page.waits_for(f"{SECOND_LANGUAGE}?.checkVisibility() ?? false", True, STATE_SECONDS):
        return "the second row of the language list"

    page.save_screenshot("Language-list")
    page.click_element(SECOND_LANGUAGE, STATE_SECONDS)
    return None


# Checks that the language button draws its flag and its chevron, and that its list is closed.
def check_button_look(page, results):
    drawn = page.waits_for(BUTTON_LOOK, [True, CHEVRON, True, False], STATE_SECONDS)
    results.check("Language button", drawn, "flag drawn, chevron, chevron drawn, list open: "
        f"{page.value_or_error(BUTTON_LOOK)}")


# Makes the key presses of LIST_KEY_PRESSES. Fails at the first one that does not bring the list into its state.
def check_list_keys(page, results):
    for key, modifiers, state in LIST_KEY_PRESSES:
        page.press_key(key, modifiers)

        if not page.waits_for(LIST_STATE, state, STATE_SECONDS):
            results.check("Language list by keyboard", False,
                f"after {'Shift+' if modifiers else ''}{key} the list is in the state "
                f"{page.value_or_error(LIST_STATE)} and not {state}")
            return

    results.check("Language list by keyboard", True,
        f"the list went through each state up to {LIST_KEY_PRESSES[-1][-1]}")


# Checks that a click outside the open language list closes it, and that the next click on the button opens it again.
def check_click_outside(page, results):
    states = []

    for element in (LANGUAGE_BUTTON, PAGE_AREA, LANGUAGE_BUTTON):
        page.click_element(element, STATE_SECONDS)
        states.append(page.value(LIST_STATE)[0])

    results.check("Click outside the open language list", states == [True, False, True],
        f"open after a click on the button, one on the page and another one on the button: {states}")
    page.press_key("Escape", 0)
    page.waits_for(f"{LIST_STATE}[0]", False, STATE_SECONDS)


# Opens the language list in a page with room for every row and checks its layout, and again once the page is too low.
# Then makes the page as high as before.
def check_list_layout(page, results):
    page.set_height(HIGH_PAGE)
    page.click_element(LANGUAGE_BUTTON, STATE_SECONDS)

    for height, scrolls in ((HIGH_PAGE, False), (LOW_PAGE, True)):
        page.set_height(height)
        fits = page.waits_for(LIST_LAYOUT, [True, True, True, True, scrolls], STATE_SECONDS)
        page.save_screenshot(f"Language-list-{height}")
        results.check("Language list layout", fits, f"below the button, right edges in line, in the page, every flag "
            f"drawn, scrolls: {page.value_or_error(LIST_LAYOUT)} at a height of {height}")

    page.set_height()


# Checks that Tab leads from the language button to the settings button, and that Enter there opens the Settings page in
# a second tab.
def check_settings_button(page, results):
    page.press_key("Tab", 0)
    page.press_key("Enter", 0)
    opened = page.waits_for(TABS, [2, "Settings"], STATE_SECONDS)
    results.check("Settings button by keyboard", opened, f"the strip holds {page.value_or_error(TABS)}")
    page.save_screenshot("Settings-page")


# Damages the saved settings, and checks that the app then starts in English and shows a message about them. Then
# removes them.
def check_damaged_settings(page, results, restarts):
    page.value(f"localStorage.setItem({SETTINGS_KEY}, '{{')")
    restarted = restarts(page)
    shown = page.waits_for(TOAST_TEXTS, DAMAGED_SETTINGS_TEXTS, STATE_SECONDS)
    flag = page.value_or_error(BUTTON_FLAG)
    results.check("Message about damaged settings", restarted and shown and flag == FIRST_FLAG,
        f"the toasts say {page.value_or_error(TOAST_TEXTS)}, and the language button shows {flag}")
    page.save_screenshot("Damaged-settings")
    page.value(f"localStorage.removeItem({SETTINGS_KEY})")


# Runs every check of this file on the started page. Reloads the page with the function restarts, which tells whether
# the app runs again, and checks that the chosen language is still there.
def check_languages(page, results, restarts):
    page.send("Emulation.setFocusEmulationEnabled", {"enabled": True})
    check_button_look(page, results)
    first_flag = page.value_or_error(BUTTON_FLAG)
    page.value(f"{LANGUAGE_BUTTON}.focus()")
    check_list_keys(page, results)
    check_settings_button(page, results)
    check_click_outside(page, results)
    check_list_layout(page, results)
    restarted = restarts(page)
    second_flag = page.value_or_error(BUTTON_FLAG)
    results.check("Language survives a reload", restarted and [first_flag, second_flag] == [FIRST_FLAG, SECOND_FLAG],
        f"the language button shows {first_flag} at the first start and {second_flag} after the reload")
    check_damaged_settings(page, results, restarts)
