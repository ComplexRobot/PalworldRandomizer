# The check that the back and forward buttons and their shortcuts act on a docked page while this one is in use, for
# browser_subpath.py, on a page with three tabs. The first one shows the licenses in the Settings page and docks at the
# left, and the last one has no other page in its history.
from browser_app import page_button
from browser_borders import PAGE_SIZE
from browser_categories import check_category
from browser_category_parts import LICENSES_CATEGORY, SETUP, category_button
from browser_docked_contents import pick
from browser_docked_tabs import DOCK_LEFT, PAGE_OF, TABS, prepare, use_last_tab
from browser_history import BACK, FORWARD, button_of
from browser_menu import tab_at
from browser_page import ALT
from cases.category_cases import EMPTY_PLACE
from cases.geometry import point_in
from cases.new_tab_page import SETTINGS_PAGE

# Which tabs are the selected one, and whether the back button is disabled.
STATE = f"""[[...document.querySelectorAll('.tab')].map(tab => tab.ariaSelected === 'true'),
    {button_of(BACK)}?.disabled]"""


# Checks under the name that the tab at the place is the selected one of the three, and that the back button is disabled
# or not.
def check_state(page, results, name, place, is_disabled):
    results.check_value(page, name, STATE, [[tab == place for tab in range(TABS)], is_disabled])


# Runs the check on the page once the app runs.
def check_docked_history(page, results):
    prepare(page)
    page.set_size(*PAGE_SIZE)
    page.click_element(tab_at(0))
    page.click_element(page_button(SETTINGS_PAGE))
    page.click_element(category_button(LICENSES_CATEGORY))
    check_category(page, results, "Category opened before the tab docks", LICENSES_CATEGORY)
    pick(page, 0, DOCK_LEFT)
    use_last_tab(page)
    check_state(page, results, "Back button beside a docked page that is not in use", TABS - 1, True)
    page.click(point_in(page.area_of(f"{PAGE_OF}({tab_at(0)})"), *EMPTY_PLACE))
    check_state(page, results, "Back button after a click into the docked page", 0, False)
    page.click_element(button_of(BACK))
    check_category(page, results, "Docked page after a click on back", SETUP)
    check_state(page, results, "Tabs after a click on back in the docked page", 0, True)
    page.save_screenshot("Docked-page-after-back")
    page.click_element(button_of(FORWARD))
    check_category(page, results, "Docked page after a click on forward", LICENSES_CATEGORY)

    for key, category in (("ArrowLeft", SETUP), ("ArrowRight", LICENSES_CATEGORY)):
        page.press_key(key, ALT)
        check_category(page, results, f"Docked page after Alt+{key}", category)

    check_state(page, results, "Tabs after the shortcuts in the docked page", 0, False)
