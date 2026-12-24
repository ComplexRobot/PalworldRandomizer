# The checks of the starts of the app that can go wrong in a real browser, for browser_subpath.py: after reloads by the
# user, with a service worker that isolates no page or does not start, in a browser that blocks the storage and with a
# full storage. Each runs on a page of its own.
import json

from browser_pages import meet_error

# The seconds to wait for the page to show a state.
STATE_SECONDS = 20

# The preferences of a Chromium profile whose user blocks the cookies and the storage of every site.
BLOCKED_STORAGE = {"profile": {"default_content_setting_values": {"cookies": 2}}}

# The access to the storage, and the name of the error with which a browser that blocks the storage answers it.
STORAGE_ACCESS = "localStorage.length"
BLOCKED_ERROR = "SecurityError"

# The start of the error that the app logs when the browser does not let it read the settings.
UNREAD_SETTINGS = f"Setup.json could not be read. {BLOCKED_ERROR}"

# The title and the text of the toast that a page without .NET shows, and the toasts of the page as such pairs.
BLOCKED_TOAST = ["The browser blocks a part of the app",
    "To work on the game files, allow cookies and site data for this page and then reload it."]
TOASTS = """[...document.querySelectorAll('.toast')].map(toast => ['.toast-title', '.toast-text']
    .map(part => toast.querySelector(part).textContent))"""

# Run before every document: writes to the console whether the document is cross-origin isolated. The servers send no
# isolation headers, so an isolated document came through the service worker and any other one did not. Chromium sends
# the message again when it brings a document back from its back/forward cache.
LOAD_MARK = "browserCheckLoad"
RECORD_LOADS = f"console.debug('{LOAD_MARK}', crossOriginIsolated);"

# The most times that the page reloads itself in a row.
RELOAD_LIMIT = 3

# The reloads by the user: hard ones, one more than RELOAD_LIMIT so that the last of them starts the app only when each
# start sets the count back, and an ordinary one. Each has its name and whether it leaves out the cache and the service
# worker, as Control+Shift+R does.
USER_RELOADS = [*((f"hard reload {number}", True) for number in range(1, RELOAD_LIMIT + 2)), ("ordinary reload", False)]

# Run before every document: counts the writes that the browser refuses.
REFUSED_WRITES = "globalThis.browserCheckRefusedWrites"
COUNT_REFUSED_WRITES = f"""{{
    const setItem = Storage.prototype.setItem;
    {REFUSED_WRITES} = 0;
    Storage.prototype.setItem = function (key, value) {{
        try {{
            setItem.call(this, key, value);
        }} catch (error) {{
            {REFUSED_WRITES}++;
            throw error;
        }}
    }};
}}"""

# The keys of the error log, of the settings and of the text of another page of the same site in local storage.
ERROR_LOG_KEY = "Palworld-Randomizer/error-log.txt"
SETTINGS_KEY = "Palworld-Randomizer/Config/Setup.json"
OTHER_KEY = "browser-check-other-page"

# A language that the page saves, as it stands in the settings.
SAVED_LANGUAGE = '"es-ES"'

# The most characters that the app keeps of its error log.
LONGEST_LOG = 100_000

# The errors that the page meets while the old log fills the storage, while another page fills it and after that.
FIRST_ERROR = "The browser check meets this error with an old log that fills the storage."
REFUSED_ERROR = "The browser check meets this error while no write fits."
LAST_ERROR = "The browser check meets this error once writes fit again."


# The JavaScript literal of the text that JSON.stringify gives for the value.
def stringified(value):
    return json.dumps(json.dumps(value, separators=(",", ":")))


# Fills local storage up to its last character with a text under the key, and gives the length of the text.
def fill_storage(key):
    return f"""(() => {{
        let text = '';

        for (let size = 2 ** 23; size >= 1; size /= 2) {{
            try {{
                localStorage.setItem({json.dumps(key)}, text + 'x'.repeat(size));
                text += 'x'.repeat(size);
            }} catch (error) {{
                if (error.name !== 'QuotaExceededError') {{
                    throw error;
                }}
            }}
        }}

        return text.length;
    }})()"""


# The text under the key in local storage, or an empty one.
def stored(key):
    return f"(localStorage.getItem({json.dumps(key)}) ?? '')"


# Whether each document of the page so far, all of which ran RECORD_LOADS, was cross-origin isolated.
def loads_of(page):
    return [text == f"{LOAD_MARK} {True}" for text in page.messages("debug") if text.startswith(LOAD_MARK)]


# Checks that the app, which started on a first visit, starts again after each of USER_RELOADS, and that each gives one
# more document under the service worker, which is the last one. Restarts reloads the page, without its cache and the
# service worker when its second argument is True, and tells whether the app runs again.
def check_user_reloads(page, results, restarts):
    for number, (name, without_cache) in enumerate(USER_RELOADS, start=1):
        restarted = restarts(page, without_cache)
        loads = loads_of(page)
        results.check(f"Start after {name}", restarted and loads.count(True) == number + 1 and loads[-1],
            f"the app runs: {restarted}, whether each document so far was isolated: {loads}, expected {number + 1} "
            f"isolated ones, one of them the last")

        if not restarted:
            return


# Checks that the app runs on a page that the browser does not let run .NET, that its only toast says so and that a
# warning in the console holds the reason.
def check_without_isolation(page, results, name, started, seconds, reason):
    page_started = page.waits_for(started, True, seconds)
    shown = page.waits_for(f"JSON.stringify({TOASTS}) === {stringified([BLOCKED_TOAST])}", True, STATE_SECONDS)
    warnings = page.messages("warning")
    isolated = page.value_or_error("crossOriginIsolated")
    page.save_screenshot(name.replace(" ", "-"))
    results.check(name, page_started and shown and isolated is False and any(reason in text for text in warnings),
        f"the app runs: {page_started}, isolated: {isolated}, toasts: {page.value_or_error(TOASTS)}, the console "
        f"warnings: {warnings}, expected with {reason!r}")


# Checks that the page with a worker that isolates no page stopped its reloads at RELOAD_LIMIT.
def check_reload_limit(page, results):
    loads = loads_of(page)
    results.check("Reloads stop at the limit", loads == [False] * (RELOAD_LIMIT + 1),
        f"whether each load was isolated: {loads}, expected one load and {RELOAD_LIMIT} reloads that were not")


# Checks that the browser blocks the storage, without which the start with blocked storage would prove nothing, and that
# the console holds the error of the settings.
def check_blocked_access(page, results):
    answer = page.value_or_error(STORAGE_ACCESS)
    results.check("Storage blocked by the browser", BLOCKED_ERROR in str(answer), f"{STORAGE_ACCESS} gives {answer}")
    errors = page.messages("error")
    results.check("Blocked settings in the console", any(UNREAD_SETTINGS in text for text in errors),
        f"the console errors: {errors}, expected with {UNREAD_SETTINGS!r}")


# Checks on a started page that the app starts again with an error log that fills the storage, that the next error cuts
# the log to its newest part so that a chosen language can be saved, and that the C# part logs again after a write that
# the browser refused. Restarts reloads the page and tells whether the app runs again, and choose_language chooses
# another language and gives what the page does not show for that, or None.
def check_full_storage(page, results, restarts, choose_language, seconds):
    length = page.value(fill_storage(ERROR_LOG_KEY))
    restarted = restarts(page)
    results.check("Start with full storage", restarted, f"an error log of {length} characters fills the storage")

    if not restarted:
        return

    page.value(meet_error(FIRST_ERROR))
    log = stored(ERROR_LOG_KEY)
    cut = page.waits_for(f"{log}.length <= {LONGEST_LOG} && {log}.includes({json.dumps(FIRST_ERROR)})", True, seconds)
    results.check("Error log cut to its newest part", cut,
        f"the log holds {page.value(f'{log}.length')} characters and ends with {page.value(f'{log}.slice(-300)')!r}")
    missing = choose_language(page)
    saved = page.waits_for(f"{stored(SETTINGS_KEY)}.includes({json.dumps(SAVED_LANGUAGE)})", True, STATE_SECONDS)
    results.check("Language saved after a full error log", missing is None and saved,
        f"the settings are {page.value(stored(SETTINGS_KEY))!r}, and the page does not show: {missing}")
    check_refused_log(page, results, seconds)


# Empties the error log, fills the storage under a key of another page, makes the page meet an error whose log entry the
# browser then refuses, frees the storage and checks that the log takes the next error.
def check_refused_log(page, results, seconds):
    page.value(f"localStorage.removeItem({json.dumps(ERROR_LOG_KEY)})")
    page.value(fill_storage(OTHER_KEY))
    refused = page.value(REFUSED_WRITES)
    page.value(meet_error(REFUSED_ERROR))
    was_refused = page.waits_for(f"{REFUSED_WRITES} > {refused}", True, STATE_SECONDS)
    page.value(f"localStorage.removeItem({json.dumps(OTHER_KEY)})")
    page.value(meet_error(LAST_ERROR))
    log = stored(ERROR_LOG_KEY)
    logged = page.waits_for(f"{log}.includes({json.dumps(LAST_ERROR)})", True, seconds)
    holds_refused = page.value(f"{log}.includes({json.dumps(REFUSED_ERROR)})")
    results.check("Error log after a refused write", was_refused and logged and not holds_refused,
        f"the browser refused a write: {was_refused}, the log holds the error of that write: {holds_refused}, and the "
        f"next error: {logged}")
