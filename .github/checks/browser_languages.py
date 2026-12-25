# The checks of the language button, its list and the settings button in a real browser, for browser_subpath.py. They
# run on a page with one tab, whose buttons they use by the real mouse and keyboard of the browser.
import json

from browser_app import LEAVE_OUT_POSITION_AREA, SETTINGS_KEY, TOASTS, TOLERANCE, restarts, wait_for_start
from browser_key_presses import check_key_presses
from browser_language_list import LANGUAGE_BUTTON, LANGUAGE_LIST, LIST_IN_WINDOW
from browser_page import SHIFT
from cases.damaged_settings import DAMAGED_TEXT, DAMAGED_TITLE
from cases.new_tab_page import SETTINGS_PAGE

# A height of the page with room for every row of the language list, and one with room for the page under a row of tabs,
# but not for every row of the list.
HIGH_PAGE = 1200
LOW_PAGE = 340

# A width of the page at which the list, which ends at the right edge of its button, has too little room at its left.
NARROWEST = 260

# The page area, whose middle lies outside the open list.
PAGE_AREA = "document.querySelector('.page-area')"

# The state of the language list: whether it is open, the place of the row with the keyboard focus, whether the button
# has the focus, and the place of the row with the check mark.
LIST_STATE = f"""(() => {{
    {LANGUAGE_LIST}
    return [list.matches(':popover-open'), rows.indexOf(document.activeElement), document.activeElement === button,
        rows.findIndex(row => row.ariaChecked === 'true')];
}})()"""

# The key presses of the language list case, as check_key_presses takes them, with the state of the list after each.
# They start at the closed list with the focus on its button, walk the list, leave it with Escape and choose the second
# language.
LIST_KEY_PRESSES = [("Space", 0, [True, 0, False, 0]), ("ArrowDown", 0, [True, 1, False, 0]),
    ("Tab", 0, [True, 2, False, 0]), ("Tab", SHIFT, [True, 1, False, 0]), ("Escape", 0, [False, -1, True, 0]),
    ("Enter", 0, [True, 0, False, 0]), ("ArrowDown", 0, [True, 1, False, 0]), ("Enter", 0, [False, -1, True, 1])]

# The place of the last language. The key presses that choose it from the closed list with the second language chosen
# and open the list again, which opens at the current language each time, and those that then choose the second one.
LAST_LANGUAGE = 16
LAST_KEY_PRESSES = [("Enter", 0, [True, 1, False, 1]), ("Tab", SHIFT, [True, 0, False, 1]),
    ("Tab", SHIFT, [True, LAST_LANGUAGE, False, 1]), ("Enter", 0, [False, -1, True, LAST_LANGUAGE]),
    ("Enter", 0, [True, LAST_LANGUAGE, False, LAST_LANGUAGE])]
SECOND_KEY_PRESSES = [("Tab", 0, [True, 0, False, LAST_LANGUAGE]), ("Tab", 0, [True, 1, False, LAST_LANGUAGE]),
    ("Enter", 0, [False, -1, True, 1])]

# The layout of the open language list: whether it lies below its button, ends at the button's right edge, lies in the
# page and shows the picture of a flag in every row, and whether it scrolls.
LIST_LAYOUT = f"""(() => {{
    {LANGUAGE_LIST}
    const [place, box] = [button, list].map(element => element.getBoundingClientRect());
    const flags = rows.map(row => row.querySelector('img'));
    return [box.top >= place.bottom, Math.abs(box.right - place.right) < {TOLERANCE}, box.bottom <= innerHeight,
        flags.length > 1 && flags.every(flag => flag.naturalWidth > 0 && flag.clientWidth > 0),
        list.scrollHeight > list.clientHeight];
}})()"""

# Whether the open language list shows the row with the check mark whole.
CURRENT_ROW_SHOWN = f"""(() => {{
    {LANGUAGE_LIST}
    const [row, box] = [rows.find(row => row.ariaChecked === 'true'), list]
        .map(element => element.getBoundingClientRect());
    return row.height > 0 && row.top >= box.top && row.bottom <= box.bottom;
}})()"""

# The language that the page states.
PAGE_LANGUAGE = "document.documentElement.lang"

# The file name of the flag that the language button shows, or null while its picture is not loaded, and the name of the
# flag of English.
BUTTON_FLAG = (f"(flag => flag?.naturalWidth > 0 ? flag.src.split('/').pop() : null)"
    f"({LANGUAGE_BUTTON}?.querySelector('img'))")
FIRST_FLAG = "US.png"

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

# The title and the text of the toast about settings that the app could not read.
DAMAGED_SETTINGS_TOAST = [DAMAGED_TITLE, DAMAGED_TEXT]

# How many tabs the strip holds and the title of the selected one.
TABS = ("[document.querySelectorAll('[role=\"tab\"]').length, "
    "document.querySelector('[role=\"tab\"][aria-selected=\"true\"] .tab-title').textContent]")


# Checks that the language button draws its flag and its chevron, and that its list is closed.
def check_button_look(page, results):
    drawn = page.waits_for(BUTTON_LOOK, [True, CHEVRON, True, False])
    results.check("Language button", drawn, "flag drawn, chevron, chevron drawn, list open: "
        f"{page.described(BUTTON_LOOK)}")


# Checks that a click outside the open language list closes it, and that the next click on the button opens it again.
def check_click_outside(page, results):
    is_open = f"{LIST_STATE}[0]"
    reached = []
    states = []

    for element, opens in ((LANGUAGE_BUTTON, True), (PAGE_AREA, False), (LANGUAGE_BUTTON, True)):
        page.click_element(element)
        reached.append(page.waits_for(is_open, opens))
        states.append(page.value(is_open))

    results.check("Click outside the open language list", all(reached),
        f"open after a click on the button, one on the page and another one on the button: {states}")
    page.press_key("Escape")
    page.wait_for(is_open, False)


# Checks that the open list shows the current language, the last one, in a page that is too low for every row. Then
# chooses the second language again and makes the page as high as before.
def check_current_in_view(page, results):
    page.set_size(height=LOW_PAGE)
    page.value(f"{LANGUAGE_BUTTON}.focus()")
    check_key_presses(page, results, "Language list opens at the last language", LIST_STATE, LAST_KEY_PRESSES)
    shown = page.waits_for(CURRENT_ROW_SHOWN, True)
    page.save_screenshot("Language-list-last")
    results.check("Current language in view", shown, f"the list shows it: {page.described(CURRENT_ROW_SHOWN)}")
    check_key_presses(page, results, "Second language chosen from the last one", LIST_STATE, SECOND_KEY_PRESSES)
    page.set_size()


# Checks that the page states English, the language of its texts, while the chosen language has no file.
def check_page_language(page, results):
    language = page.value(PAGE_LANGUAGE)
    results.check("Language that the page states", language == "en", f"the page states {language!r}")


# Checks the layout of the open list again without the style of web views with position-area, and in a window whose left
# edge is closer to the right edge of the button than the list is wide.
def check_older_web_view(page, results):
    page.press_key("Escape")
    taken = page.value(LEAVE_OUT_POSITION_AREA)
    results.check("Style for web views with position-area", taken == 1, f"the style sheets held {taken} such rules")
    check_list_layout(page, results, "Language list layout in an older web view")
    page.press_key("Escape")
    page.set_size(NARROWEST, HIGH_PAGE)
    page.click_element(LANGUAGE_BUTTON)
    fits = page.waits_for(LIST_IN_WINDOW, [True] * 4)
    page.save_screenshot("Language-list-older")
    results.check("Language list in a narrow older web view", fits,
        f"below the button, in the window at the left, right and bottom: {page.described(LIST_IN_WINDOW)}")
    page.set_size()


# Opens the language list in a page with room for every row and checks its layout under the name, and again once the
# page is too low. Then makes the page as high as before.
def check_list_layout(page, results, name="Language list layout"):
    page.set_size(height=HIGH_PAGE)
    page.click_element(LANGUAGE_BUTTON)

    for height, scrolls in ((HIGH_PAGE, False), (LOW_PAGE, True)):
        page.set_size(height=height)
        fits = page.waits_for(LIST_LAYOUT, [True, True, True, True, scrolls])
        page.save_screenshot(f"Language-list-{height}")
        results.check(name, fits, f"below the button, right edges in line, in the page, every flag "
            f"drawn, scrolls: {page.described(LIST_LAYOUT)} at a height of {height}")

    page.set_size()


# Checks that Tab leads from the language button to the settings button, and that Enter there opens the Settings page in
# a second tab.
def check_settings_button(page, results):
    page.press_key("Tab")
    page.press_key("Enter")
    opened = page.waits_for(TABS, [2, SETTINGS_PAGE])
    results.check("Settings button by keyboard", opened, f"the strip holds {page.described(TABS)}")
    page.save_screenshot("Settings-page")


# Damages the saved settings, and checks that the app then starts in English and shows a message about them. Then
# removes them.
def check_damaged_settings(page, results):
    key = json.dumps(SETTINGS_KEY)
    page.value(f"localStorage.setItem({key}, '{{')")
    restarted = restarts(page)
    shown = page.waits_for(TOASTS, [DAMAGED_SETTINGS_TOAST])
    flag = page.value(BUTTON_FLAG)
    results.check("Message about damaged settings", restarted and shown and flag == FIRST_FLAG,
        f"the toasts say {page.described(TOASTS)}, and the language button shows {flag}")
    page.save_screenshot("Damaged-settings")
    page.value(f"localStorage.removeItem({key})")


# Runs every check of this file on the page once the app runs.
def check_languages(page, results):
    wait_for_start(page)
    page.emulate_focus()
    check_button_look(page, results)
    page.value(f"{LANGUAGE_BUTTON}.focus()")
    check_key_presses(page, results, "Language list by keyboard", LIST_STATE, LIST_KEY_PRESSES)
    check_settings_button(page, results)
    check_page_language(page, results)
    check_click_outside(page, results)
    check_current_in_view(page, results)
    check_list_layout(page, results)
    check_older_web_view(page, results)
    check_damaged_settings(page, results)
