# The checks of the first start of the app under the subpath of a server, for browser_subpath.py: it shows usable
# controls and a closed splash with nothing in the error log, the page is cross-origin isolated, the service worker's
# scope is the subpath, .NET starts, but the page asks for no file of it before its splash has closed, the error log
# holds an entry after the page met an error and after the browser refused a settings write, and the app starts again
# after a reload.
import json

from browser_app import (ERROR_LOG, PAGE_ERROR, PAGE_STATE, SPLASH_IS_CLOSED, check_logged, meet_error, restarts,
    starts_dotnet, wait_for_start)
from browser_language_list import choose_second_language
from browsers.settings_key import SETTINGS_FOLDER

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
    page.value(meet_error(PAGE_ERROR))
    check_logged(page, results, "Error log entry from an error of the page", PAGE_ERROR)
    choose_second_language(page)
    check_logged(page, results, "Error log entry from a reported error", REFUSED_WRITE)
    check_reload(page, results)


# Checks that .NET starts, and that the page asked for no file of it before its splash closed.
def check_dotnet_start(page, results):
    started = starts_dotnet(page)
    closed = SPLASH_CLOSED in page.messages("debug")
    early = [address for address in page.requests_before(SPLASH_CLOSED) if DOTNET_FOLDER in address]
    results.check(".NET after the splash", started and closed and not early,
        f".NET started: {started}, the splash closed: {closed}, and before that the page asked for {early}")


# Checks that the app runs again after a reload. When it does not, prints the state of the page and what it asked for
# since the reload.
def check_reload(page, results):
    requested = len(page.requests())
    restarted = restarts(page)
    results.check("Start after a reload", restarted, "the app started again" if restarted else
        f"the app did not start again, with the page {page.described(PAGE_STATE)} and the requests "
        f"{page.requests()[requested:]}")
