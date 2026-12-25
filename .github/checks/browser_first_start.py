# The checks of the first start of the app under the subpath of a server, for browser_subpath.py: it shows usable
# controls and a closed splash with nothing in the error log, its accessibility tree starts with the tab strip's named
# tab list and tab, then the strip's buttons, the language button, the settings button and the page as a tab panel with
# the name of its tab, the page is cross-origin isolated, the service worker's scope is the subpath, the page asks for
# no file of .NET before its splash has closed, the error log holds an entry after the page met an error and after the
# browser refused a settings write, the app starts again after a reload, and the keyboard reaches and uses each control
# of the tab strip.
import json

from browser_app import (ERROR_LOG, PAGE_ERROR, PAGE_STATE, PLUS, SETTINGS_FOLDER, SPLASH_IS_CLOSED, START_SECONDS,
    STRIP_STATE, check_logged, meet_error, restarts, wait_for_start)
from browser_languages import choose_second_language
from browser_page import CONTROL, SHIFT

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

# The folder of the files of .NET, and whether the page has loaded one of them.
DOTNET_FOLDER = "/_framework/"
DOTNET_FILE_LOADED = f"performance.getEntriesByType('resource').some(entry => entry.name.includes('{DOTNET_FOLDER}'))"

# The controls that the accessibility tree of the started app holds first, each as its role, its name, whether it is
# the selected tab, and whether it lies in the tab list, but not in a tab. ARIA allows only tabs in a tab list.
STRIP_CONTROLS = [("tablist", "Open tabs", False, False), ("tab", "New Tab", True, True),
    ("button", "Close tab New Tab", False, False), ("button", "New tab", False, False),
    ("button", "Language", False, False), ("button", "Settings", False, False), ("tabpanel", "New Tab", False, False)]
CONTROL_ROLES = {role for role, _, _, _ in STRIP_CONTROLS}

# The name of each modifier key in a message, by its flag.
MODIFIER_NAMES = {0: "", CONTROL: "Control+", SHIFT: "Shift+"}

# The key presses of the keyboard case, from a page with one tab and the focus in its search box: the key, its modifier
# flags, the state of the strip after it and the name of the screenshot of that state, if any. They go back over the
# settings button and the language button to the plus, the close button and the tab, and forth to the plus. They add a
# second tab, go back to the first one, select it and close it, which leaves an Undo item in its place. Then they bring
# the tab back with that item, which gives the tab the focus, go to the second tab and move it before the first one and
# back, with the focus on it. The Tab key goes from there to the plus, past the close button of a tab that is not
# selected, and back to that of the selected tab, which closes its tab and gives the focus to the other one.
KEY_PRESSES = [("Tab", SHIFT, [-1, 1, 0, True], None), ("Tab", SHIFT, [-1, 1, 0, True], None),
    ("Tab", SHIFT, [2, 1, 0, True], "Focused-plus"), ("Tab", SHIFT, [1, 1, 0, True], "Focused-close-button"),
    ("Tab", SHIFT, [0, 1, 0, True], "Focused-tab"), ("Tab", 0, [1, 1, 0, True], None),
    ("Tab", 0, [2, 1, 0, True], None), ("Enter", 0, [4, 2, 1, True], None),
    ("Tab", SHIFT, [3, 2, 1, True], None), ("Tab", SHIFT, [2, 2, 1, True], None),
    ("ArrowLeft", 0, [0, 2, 1, True], None), ("Enter", 0, [0, 2, 0, True], None), ("Delete", 0, [1, 1, 0, True], None),
    ("Tab", SHIFT, [0, 1, 0, True], None), ("Enter", 0, [0, 2, 0, True], None), ("ArrowLeft", 0, [2, 2, 0, True], None),
    ("ArrowLeft", CONTROL, [0, 2, 1, True], None), ("ArrowRight", CONTROL, [2, 2, 0, True], None),
    ("Tab", 0, [4, 2, 0, True], None), ("Tab", SHIFT, [1, 2, 0, True], None), ("Enter", 0, [1, 1, 0, True], None)]

# The state of the strip after a click of the mouse on the plus that follows the key presses: the search box of the new
# page has the focus.
STATE_AFTER_CLICK = [-1, 2, 1, True]
KEYBOARD_CHECK = "Tab strip by keyboard"

# The scope of the service worker that controls the page, or null.
SERVICE_WORKER_SCOPE = "navigator.serviceWorker.getRegistration().then(registration => registration?.scope ?? null)"


# Runs every check of this file on the page, which ran REFUSE_SETTINGS_WRITES and RECORD_SPLASH_CLOSE.
def check_first_start(page, results):
    wait_for_start(page)
    logged = page.value(ERROR_LOG)
    results.check("Browser start", logged is None,
        f"the page at {page.address} shows usable controls and a closed splash screen after up to {START_SECONDS} s, "
        f"and the error log holds {logged!r}")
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


# Checks that the page loads a file of .NET, and that it asked for none before its splash closed.
def check_dotnet_start(page, results):
    loaded = page.waits_for(DOTNET_FILE_LOADED, True, START_SECONDS)
    closed = SPLASH_CLOSED in page.messages("debug")
    early = [address for address in page.requests_before(SPLASH_CLOSED) if DOTNET_FOLDER in address]
    results.check(".NET after the splash", loaded and closed and not early,
        f"the page loaded a file of .NET: {loaded}, its splash closed: {closed}, and before that it asked for {early}")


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


# Makes the key presses of KEY_PRESSES on the reloaded page and then clicks the plus with the mouse. Fails at the first
# one that does not bring the strip into its state.
def check_keyboard(page, results):
    page.emulate_focus()

    for key, modifiers, state, screenshot in KEY_PRESSES:
        page.press_key(key, modifiers)

        if not strip_reaches(page, state, f"{MODIFIER_NAMES[modifiers]}{key}", results):
            return

        if screenshot:
            page.save_screenshot(screenshot)

    page.click_element(PLUS)

    if strip_reaches(page, STATE_AFTER_CLICK, "the click on the plus", results):
        results.check(KEYBOARD_CHECK, True, f"the strip went through each state up to {STATE_AFTER_CLICK}")


# Whether the tab strip gets into the state, and a failed check that names the action before it when it does not.
def strip_reaches(page, state, action, results):
    reached = page.waits_for(STRIP_STATE, state)

    if not reached:
        results.check(KEYBOARD_CHECK, False,
            f"after {action} the strip is in the state {page.described(STRIP_STATE)} and not {state}")

    return reached
