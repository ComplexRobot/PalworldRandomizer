# The checks of the first start of the app under the subpath of a server, for browser_subpath.py: it shows usable
# controls and a closed splash with nothing in the error log, its accessibility tree starts with the tab strip's named
# tab list and tab, then the strip's buttons, the language button, the settings button and the page as a tab panel with
# the name of its tab, the page is cross-origin isolated, the service worker's scope is the subpath, .NET starts, but
# the page asks for no file of it before its splash has closed, the error log holds an entry after the page met an
# error and after the browser refused a settings write, the app starts again after a reload, and the keyboard reaches
# and uses each control of the tab strip.
import json

from browser_app import (ERROR_LOG, PAGE_ERROR, PAGE_STATE, PLUS, SPLASH_IS_CLOSED, STRIP_STATE,
    check_logged, meet_error, restarts, starts_dotnet, wait_for_start)
from browser_key_presses import check_key_presses
from browser_language_list import choose_second_language
from browser_page import CONTROL, SHIFT
from browsers.settings_key import SETTINGS_FOLDER
from cases.new_tab_page import NEW_TAB

# The text of the error that the browser throws for a settings write.
REFUSED_WRITE = "The browser check refuses this settings write."

# Run before every document: makes local storage throw REFUSED_WRITE for every settings write.
REFUSE_SETTINGS_WRITES = f"""{{
    const setItem = Storage.prototype.setItem;
    Storage.prototype.setItem = function (key, value) {{
        if (key.startsWith({json.dumps(SETTINGS_FOLDER)})) {{
            throw new Error({json.dumps(REFUSED_WRITE)});
        }}
        setItem.call(this, key, value);
    }};
}}"""

# Run before every document: writes SPLASH_CLOSED to the console when the splash gets the class that closes it, before
# the scripts of the page go on after that.
SPLASH_CLOSED = "browserCheckSplashClosed"
RECORD_SPLASH_CLOSE = f"""new MutationObserver((_, observer) => {{
    if ({SPLASH_IS_CLOSED}) {{
        observer.disconnect();
        console.debug('{SPLASH_CLOSED}');
    }}
}}).observe(document, {{ subtree: true, attributes: true, attributeFilter: ['class'] }});"""

# The folder of the files of .NET.
DOTNET_FOLDER = "/_framework/"

# The controls that the accessibility tree of the started app holds first, each as its role, its name, whether it is
# the selected tab, and whether it lies in the tab list, but not in a tab. ARIA allows only tabs in a tab list.
STRIP_CONTROLS = [("tablist", "Open tabs", False, False), ("tab", NEW_TAB, True, True),
    ("button", f"Close tab {NEW_TAB}", False, False), ("button", "New tab", False, False),
    ("button", "Language", False, False), ("button", "Settings", False, False), ("tabpanel", NEW_TAB, False, False)]
CONTROL_ROLES = {role for role, _, _, _ in STRIP_CONTROLS}

# The key presses of the keyboard case, as check_key_presses takes them, with the state of the strip after each. They
# start on a page with one tab and the focus in its search box and go back over the settings button and the language
# button to the plus, the close button and the tab, and forth to the plus. They add a second tab, whose search box gets
# the focus, go back over the same buttons and the plus to the first tab, select it and close it, which leaves an Undo
# item in its place. Then they bring the tab back with that item, which gives the tab the focus, go to the second tab
# and move it before the first one and back, with the focus on it. The Tab key goes from there to the plus, past the
# close button of a tab that is not selected, and back to that of the selected tab, which closes its tab and gives the
# focus to the other one.
KEY_PRESSES = [("Tab", SHIFT, [-1, 1, 0, True]), ("Tab", SHIFT, [-1, 1, 0, True]),
    ("Tab", SHIFT, [2, 1, 0, True], "Focused-plus"), ("Tab", SHIFT, [1, 1, 0, True], "Focused-close-button"),
    ("Tab", SHIFT, [0, 1, 0, True], "Focused-tab"), ("Tab", 0, [1, 1, 0, True]), ("Tab", 0, [2, 1, 0, True]),
    ("Enter", 0, [-1, 2, 1, True]), ("Tab", SHIFT, [-1, 2, 1, True]), ("Tab", SHIFT, [-1, 2, 1, True]),
    ("Tab", SHIFT, [4, 2, 1, True]), ("Tab", SHIFT, [3, 2, 1, True]), ("Tab", SHIFT, [2, 2, 1, True]),
    ("ArrowLeft", 0, [0, 2, 1, True]), ("Enter", 0, [0, 2, 0, True]), ("Delete", 0, [1, 1, 0, True]),
    ("Tab", SHIFT, [0, 1, 0, True]), ("Enter", 0, [0, 2, 0, True]), ("ArrowLeft", 0, [2, 2, 0, True]),
    ("ArrowLeft", CONTROL, [0, 2, 1, True]), ("ArrowRight", CONTROL, [2, 2, 0, True]), ("Tab", 0, [4, 2, 0, True]),
    ("Tab", SHIFT, [1, 2, 0, True]), ("Enter", 0, [1, 1, 0, True])]

# The state of the strip after a click of the mouse on the plus that follows the key presses: the search box of the new
# page has the focus.
STATE_AFTER_CLICK = [-1, 2, 1, True]

# The scope of the service worker that is registered for the address of the page, or null.
SERVICE_WORKER_SCOPE = "navigator.serviceWorker.getRegistration().then(registration => registration?.scope ?? null)"


# Runs every check of this file on the page, which ran REFUSE_SETTINGS_WRITES and RECORD_SPLASH_CLOSE.
def check_first_start(page, results):
    wait_for_start(page)
    logged = page.value(ERROR_LOG)
    results.check("Browser start", logged is None,
        f"the page at {page.address} shows usable controls and a closed splash screen, and the error log holds "
        f"{logged!r}")
    isolated = page.value("crossOriginIsolated")
    results.check("Cross-origin isolation", isolated is True, f"crossOriginIsolated is {isolated}")
    scope = page.value(SERVICE_WORKER_SCOPE)
    results.check("Service worker scope", scope == page.address,
        f"the scope is {scope}, and the subpath {page.address}")
    check_dotnet_start(page, results)
    page.save_screenshot("Started")
    controls = accessible_controls(page)
    results.check("Accessible tab strip and page", controls[:len(STRIP_CONTROLS)] == STRIP_CONTROLS,
        f"the accessibility tree holds {controls}")
    page.value(meet_error(PAGE_ERROR))
    check_logged(page, results, "Error log entry from an error of the page", PAGE_ERROR)
    choose_second_language(page)
    check_logged(page, results, "Error log entry from a reported error", REFUSED_WRITE)
    check_reload(page, results)
    check_keyboard(page, results)


# Checks that .NET starts, and that the page asked for no file of it before its splash closed.
def check_dotnet_start(page, results):
    started = starts_dotnet(page)
    closed = SPLASH_CLOSED in page.messages("debug")
    early = [address for address in page.requests_before(SPLASH_CLOSED) if DOTNET_FOLDER in address]
    results.check(".NET after the splash", started and closed and not early,
        f".NET started: {started}, the splash closed: {closed}, and before that the page asked for {early}")


# The controls with a role of CONTROL_ROLES in Chromium's accessibility tree of the page, depth first, as STRIP_CONTROLS
# gives them.
def accessible_controls(page):
    nodes = {node["nodeId"]: node for node in page.send("Accessibility.getFullAXTree")["nodes"]}

    # The controls of the node and below it, where the parent role is that of the closest control above it.
    def walk(node, parent_role):
        role = None if node["ignored"] else node["role"]["value"]

        if role in CONTROL_ROLES:
            selected = any(state["name"] == "selected" and state["value"]["value"]
                for state in node.get("properties", []))
            yield role, node["name"]["value"], selected, parent_role == "tablist"

        for child in node.get("childIds", []):
            if child in nodes:
                yield from walk(nodes[child], role if role in CONTROL_ROLES else parent_role)

    return [control for node in nodes.values() if "parentId" not in node for control in walk(node, None)]


# Checks that the app runs again after a reload. When it does not, prints the state of the page and what it asked for
# since the reload.
def check_reload(page, results):
    requested = len(page.requests())
    restarted = restarts(page)
    results.check("Start after a reload", restarted, "the app started again" if restarted else
        f"the app did not start again, with the page {page.described(PAGE_STATE)} and the requests "
        f"{page.requests()[requested:]}")


# Checks the key presses of KEY_PRESSES on the reloaded page, and then a click of the mouse on the plus.
def check_keyboard(page, results):
    page.emulate_focus()
    check_key_presses(page, results, "Tab strip by keyboard", STRIP_STATE, KEY_PRESSES)
    page.click_element(PLUS)
    results.check_value(page, "Click on the plus after the keys", STRIP_STATE, STATE_AFTER_CLICK)
