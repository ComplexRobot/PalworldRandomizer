# The checks that the user reaches and reads the panel and its strip on each page with one panel, in a real browser, for
# browser_subpath.py: in the least window of the desktop app with a text size of 200 percent and in a contrast theme.
# browser_panels.py checks the same on the page with two panels.
from browser_app import PLUS, page_button, wait_for_start
from browser_borders import IS_OPEN
from browser_category_parts import PANEL
from browser_desktop_window import DRAWN_BUTTONS, show_window
from browser_panel_parts import strip_of
from browser_panels import check_looks, check_reach, click_in_view
from browser_text_size import LARGE, STANDARD
from cases.new_tab_page import FOUND_PAGE, FOUND_PANEL, PAGES, SETTINGS_PAGE
from desktop.least_window import LEAST_SIZE

# The titles of the pages, each with that of its panel.
PANELS = {SETTINGS_PAGE: PANEL, PAGES[0]: PANEL, FOUND_PAGE: FOUND_PANEL}


# Checks the strip on the page with the title, opens the panel by it and checks the panel.
def check_panel(page, results, title, panel):
    page.area_of(strip_of(panel))
    check_reach(page, results, f"of {title} beside the strip")
    check_looks(page, results, f"Strip of {title} in the least window and a contrast theme")
    click_in_view(page, strip_of(panel))
    page.wait_for(IS_OPEN, True)
    check_reach(page, results, f"of {title} under the open panel")
    check_looks(page, results, f"Panel of {title} in the least window and a contrast theme")


# Runs every check of this file on the page once the app runs, on each page in a tab of its own.
def check_least_panels(page, results):
    wait_for_start(page)
    show_window(page, DRAWN_BUTTONS)
    page.emulate_contrast_theme(True)

    for title, panel in PANELS.items():
        page.click_element(PLUS)
        page.click_element(page_button(title))
        page.set_text_size(LARGE)
        page.set_size(*LEAST_SIZE)
        check_panel(page, results, title, panel)
        page.set_text_size(STANDARD)
        page.set_size()
