# The checks of the back and forward buttons and their lists in a real browser, for browser_subpath.py. They run on a
# page with one tab and use the buttons by the real mouse and keyboard of the browser. No page of the app adds
# an entry to its history yet, so the checks take the tabs of the window from the properties that React keeps on the
# page area, and change the history with the command that a page would use.
import json

from browser_app import wait_for_start
from browser_languages import LEAVE_OUT_POSITION_AREA
from browser_page import RIGHT_BUTTON

# The buttons by their names.
BACK = "Back"
FORWARD = "Forward"

# The title of the first entry, which has no text of its own and goes by the title of its page.
FIRST = "New Tab"

# Gives the page of the selected tab a history of six entries, of which the fourth is current.
SET_HISTORY = """(() => {
    const area = document.querySelector('.page-area');
    let part = area[Object.keys(area).find(key => key.startsWith('__reactFiber$'))];

    while (part.memoizedProps?.Tabs === undefined) {
        part = part.return;
    }

    const tabs = part.memoizedProps.Tabs;
    tabs.ChangeHistory(tabs.State.getState().SelectedId, history => ({
        Behind: [{ Text: 'Third' }, { Text: 'Second' }, history.Current],
        Current: { Text: 'Fourth' },
        Ahead: [{ Text: 'Fifth' }, { Text: 'Sixth' }],
    }));
})()"""

# Keeps for each right-click whether the app canceled the menu of the browser.
WATCH_RIGHT_CLICKS = """(() => {
    globalThis.browserCheckRightClicks = [];
    addEventListener('contextmenu', event => {
        globalThis.browserCheckRightClicks.push(event.defaultPrevented);
    });
})()"""
RIGHT_CLICKS = "globalThis.browserCheckRightClicks"

# Whether each button has a height and lies below the tab strip and above the page.
BUTTON_PLACES = """(() => {
    const areaOf = part => part.getBoundingClientRect();
    const [strip, page] = ['.tab-strip', '.page-area'].map(selector => areaOf(document.querySelector(selector)));
    return [...document.querySelectorAll('.history-button')].map(areaOf)
        .map(button => button.height > 0 && button.top >= strip.bottom && button.bottom <= page.top);
})()"""

# The state of the lists: the name of the open one or null, the titles of its rows, and the control with the focus, by
# its name or by the title of its row.
LIST_STATE = """(() => {
    const list = document.querySelector('.history-buttons [role="menu"]:popover-open');
    const rows = [...list?.querySelectorAll('[role="menuitem"]') ?? []];
    const focused = document.activeElement;
    return { open: list?.ariaLabel ?? null, rows: rows.map(row => row.textContent),
        focused: rows.includes(focused) ? focused.textContent : focused.ariaLabel };
})()"""


# The button of the name.
def button_of(name):
    return f"document.querySelector('.history-button[aria-label={json.dumps(name)}]')"


# The row at the place in the open list.
def row_at(place):
    return f"document.querySelectorAll('[role=\"menu\"]:popover-open [role=\"menuitem\"]')[{place}]"


# Whether the open list lies below the button of the name and starts at its left edge.
def list_place(name):
    return f"""(() => {{
        const [button, list] = [{button_of(name)}, document.querySelector('[role="menu"]:popover-open')]
            .map(element => element.getBoundingClientRect());
        return [list.top >= button.bottom, Math.abs(list.left - button.left) < 1];
    }})()"""


# Clicks the button of the name with the right mouse button.
def right_click(page, name):
    page.click_element(button_of(name), RIGHT_BUTTON)


# Checks under the name that the list of the button is open with the rows and the focus on the row at the place.
def check_open(page, results, name, button, rows, place=0):
    results.check_value(page, name, LIST_STATE, {"open": button, "rows": rows, "focused": rows[place]})


# Checks under the name that no list is open and that the button has the focus.
def check_closed(page, results, name, button):
    results.check_value(page, name, LIST_STATE, {"open": None, "rows": [], "focused": button})


# Checks the list of the back button: its place, the keys that move in it, Escape and Enter. Leaves the second entry
# current.
def check_back_list(page, results):
    behind = ["Third", "Second", FIRST]
    right_click(page, BACK)
    check_open(page, results, "Right-click on back", BACK, behind)
    results.check_value(page, "Back list below its button, left edges in line", list_place(BACK), [True, True])
    page.save_screenshot("History-list")
    page.press_key("ArrowDown")
    check_open(page, results, "Down in the back list", BACK, behind, 1)
    page.press_key("Escape")
    check_closed(page, results, "Escape in the back list", BACK)
    right_click(page, BACK)
    check_open(page, results, "Back list opened again", BACK, behind)
    page.press_key("ArrowDown")
    check_open(page, results, "Down in the back list opened again", BACK, behind, 1)
    page.press_key("Enter")
    check_closed(page, results, "Enter in the back list", BACK)


# Checks the list of the forward button after check_back_list: its place and a click on a row, which makes the fifth
# entry current, as the list of the back button then shows.
def check_forward_list(page, results):
    right_click(page, FORWARD)
    check_open(page, results, "Right-click on forward", FORWARD, ["Third", "Fourth", "Fifth", "Sixth"])
    results.check_value(page, "Forward list below its button, left edges in line", list_place(FORWARD), [True, True])
    page.click_element(row_at(2))
    check_closed(page, results, "Click in the forward list", FORWARD)
    right_click(page, BACK)
    check_open(page, results, "Entries behind the clicked one", BACK, ["Fourth", "Third", "Second", FIRST])


# Checks after check_forward_list, which leaves the back list open, that this one keeps its place in a web view without
# position-area.
def check_older_web_view(page, results):
    page.press_key("Escape")
    check_closed(page, results, "Escape in the back list before it opens in an older web view", BACK)
    page.value(LEAVE_OUT_POSITION_AREA)
    right_click(page, BACK)
    results.check_value(page, "Back list below its button in an older web view", list_place(BACK), [True, True])


# Runs every check of this file on the page once the app runs.
def check_history(page, results):
    wait_for_start(page)
    page.emulate_focus()
    page.value(WATCH_RIGHT_CLICKS)
    page.value(SET_HISTORY)
    results.check_value(page, "History buttons between the tabs and the page", BUTTON_PLACES, [True, True])
    check_back_list(page, results)
    check_forward_list(page, results)
    check_older_web_view(page, results)
    results.check_value(page, "No menu of the browser on the history buttons", RIGHT_CLICKS, [True] * 5)
