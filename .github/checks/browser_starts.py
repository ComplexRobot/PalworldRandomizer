# The checks of the starts of the app that can go wrong in a real browser, for browser_subpath.py: before .NET has
# loaded, with a .NET that does not load or gets no memory, after reloads by the user, with a full storage, with a
# service worker that isolates no page or does not start, and in a browser that blocks the storage. Each runs on a page
# of its own.
import json

from browser_app import (ERROR_LOG, ERROR_LOG_KEY, LOG_SECONDS, PAGE_ERROR, PLUS, STRIP_STATE, TOASTS,
    Reload, check_logged, meet_error, restarts, starts, starts_dotnet, wait_for_start)
from browser_files import check_unkept_drop, missing_file_toast
from browser_language_list import choose_second_language
from browser_pages import ERROR_TITLE
from browsers.browser_driver import BLOCKED_TITLE
from browsers.faulty_dotnet_handler import DOTNET_SCRIPT
from browsers.page_toasts import LATE_TOAST, MISSING_TITLE
from browsers.planted_files import PLANTED_FILES
from browsers.settings_key import SETTINGS_KEY
from browsers.start_limits import DOTNET_SECONDS
from cases.damaged_settings import DAMAGED_FILE

# The access to the storage, and the name of the error with which a browser that blocks the storage answers it.
STORAGE_ACCESS = "localStorage.length"
BLOCKED_ERROR = "SecurityError"

# The start of the error that the app logs when the browser does not let it read the settings.
UNREAD_SETTINGS = f"{DAMAGED_FILE} {BLOCKED_ERROR}"

# The title and the text of the toast that a page without .NET shows: in a browser that blocks the storage, without the
# script of the service worker, and at the limit of the reloads.
BLOCKED_TOAST = [BLOCKED_TITLE,
    "To work on the game files, allow cookies and site data for this page and then reload it."]
FAILED_WORKER_TOAST = [MISSING_TITLE,
    "A file for the work on the game files did not load or start. Reload the page to try again."]
RELOAD_LIMIT_TOAST = [MISSING_TITLE,
    "The browser does not let this page work on the game files. Reload it, or try another browser."]

# The toasts of a start of .NET that gets no memory and of one that ends for any other reason.
NO_MEMORY_TOAST = [MISSING_TITLE,
    "The browser refused the memory for the work on the game files. Open the app in a new browser tab."]
NOT_STARTED_TOAST = [MISSING_TITLE,
    "The work on the game files cannot start. Open the app in a new browser tab or in another browser."]

# The start of the error of .NET about a file that did not load. One ends its start, and .NET leaves others to the page.
FAILED_DOWNLOAD = "Error: download '"

# The seconds after which the page tells the user that .NET has not started.
LIMIT_SECONDS = 60

# Run before every document: keeps each timer of LIMIT_SECONDS or longer in a list and does not start it, so that a case
# reads its milliseconds and ends it without the wait.
LONG_TIMERS = "globalThis.browserCheckLongTimers"
HOLD_LONG_TIMERS = f"""{{
    const start = globalThis.setTimeout;
    {LONG_TIMERS} = [];
    globalThis.setTimeout = (act, milliseconds, ...values) => milliseconds >= {LIMIT_SECONDS * 1000}
        ? -{LONG_TIMERS}.push({{ act, milliseconds }}) : start(act, milliseconds, ...values);
}}"""

# The messages with which browsers refuse memory: that of Chromium, and that of Safari, which .NET replaces by its own.
REFUSED_MEMORY = {"Chromium": "WebAssembly.Memory(): could not allocate memory", "Safari": "Out of memory"}

# Run before every document: writes to the console whether the document is cross-origin isolated. The servers send no
# isolation headers, so an isolated document came through the service worker and any other one did not. Chromium sends
# the message again when it brings a document back from its back/forward cache.
LOAD_MARK = "browserCheckLoad"
RECORD_LOADS = f"console.debug('{LOAD_MARK}', crossOriginIsolated);"

# The most times that the page reloads itself in a row.
RELOAD_LIMIT = 3

# What the console of a page without .NET names as the reason: too many reloads, the answer 404 for the script of the
# service worker and, in the words of Chromium, a profile that blocks the storage.
RELOAD_LIMIT_REASON = f"The page reloaded {RELOAD_LIMIT} times and is still not cross-origin isolated."
FAILED_REGISTRATION_REASON = "(404)"
BLOCKED_STORAGE_REASON = "The user denied permission to use Service Worker"

# The reloads by the user, each with its name and its kind: an ordinary one, and hard ones, one more than RELOAD_LIMIT
# so that the last of them starts the app only when each start sets the count back.
USER_RELOADS = [("ordinary reload", Reload.BY_BROWSER),
    *((f"hard reload {number}", Reload.WITHOUT_CACHE) for number in range(1, RELOAD_LIMIT + 2))]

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

# The key in local storage of the text of another page of the same site.
OTHER_KEY = "browser-check-other-page"

# A language that the page saves, as it stands in the settings.
SAVED_LANGUAGE = '"es-ES"'

# The most characters that the app keeps of its error log.
LONGEST_LOG = 100_000

# The name of the error of a browser without space left.
FULL_ERROR = "QuotaExceededError"

# How many characters fill_storage first tries to write. The storage has to hold fewer than twice as many.
FIRST_FILL = 2 ** 23

# How much of the end of the error log a message shows, in characters.
SHOWN_LOG = 300

# The errors that the page meets while the old log fills the storage, while another page fills it and after that.
FIRST_ERROR = "The browser check meets this error with an old log that fills the storage."
REFUSED_ERROR = "The browser check meets this error while no write fits."
LAST_ERROR = "The browser check meets this error once writes fit again."


# Fills local storage up to its last character with a text under the key, and gives the length of the text.
def fill_storage(key):
    return f"""(() => {{
        let text = '';

        for (let size = {FIRST_FILL}; size >= 1; size /= 2) {{
            try {{
                const longer = `${{text}}${{'x'.repeat(size)}}`;
                localStorage.setItem({json.dumps(key)}, longer);
                text = longer;
            }} catch (error) {{
                if (error.name !== '{FULL_ERROR}') {{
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


# Run before every document: refuses the memory of .NET with the message.
def refuse_memory(message):
    return f"WebAssembly.Memory = class {{ constructor() {{ throw new RangeError({json.dumps(message)}); }} }};"


# Checks under the name that .NET starts in time on the page, whose app runs.
def check_dotnet_starts(page, results, name):
    started = starts_dotnet(page)
    results.check(name, started, f".NET started: {started}")


# Checks on the page, whose server holds back the script that starts .NET until release_dotnet, that the page adds a tab
# all the same, that the error log holds an error of the page before that, and that a toast tells of the late start. The
# page ran HOLD_LONG_TIMERS.
def check_without_dotnet(server, page, results):
    wait_for_start(page)
    held = server.holds_dotnet(DOTNET_SECONDS)
    page.click_element(PLUS)
    added = page.waits_for(f"{STRIP_STATE}[1]", 2)
    results.check("Usable before .NET has loaded", held and added,
        f"the server held back {DOTNET_SCRIPT} before a click on the plus: {held}, and the strip is in the state "
        f"{page.described(STRIP_STATE)} after it")
    page.value(meet_error(PAGE_ERROR))
    check_logged(page, results, "Error log entry from an error before .NET has loaded", PAGE_ERROR)
    check_late_dotnet(server, page, results)


# Checks that the page waits LIMIT_SECONDS for .NET, that it then shows LATE_TOAST below the toast of PAGE_ERROR, and
# that LATE_TOAST alone goes once the server sends the script and .NET runs.
def check_late_dotnet(server, page, results):
    error_toast = [ERROR_TITLE, PAGE_ERROR]
    results.check_value(page, "Limit of the start of .NET", f"{LONG_TIMERS}.map(timer => timer.milliseconds)",
        [LIMIT_SECONDS * 1000])
    results.check_value(page, "No toast before the limit", TOASTS, [error_toast])
    page.value(f"{LONG_TIMERS}[0].act()")
    results.check_value(page, "Toast of a late .NET", TOASTS, [error_toast, LATE_TOAST])
    page.save_screenshot("Late-.NET")
    server.release_dotnet()
    check_dotnet_starts(page, results, ".NET after its limit")
    results.check_value(page, "Toast of a late .NET gone", TOASTS, [error_toast])


# Checks on a page whose .NET does not start, for the cause that the name tells, that the app starts, that the error log
# holds the text at least the times, and that the toast is then the only one.
def check_failed_dotnet(name, text, times, toast, page, results):
    wait_for_start(page)
    count = f"(({ERROR_LOG} ?? '').split({json.dumps(text)}).length - 1)"
    logged = page.waits_for(f"{count} >= {times}", True, LOG_SECONDS)
    results.check(f"Error log entry from {name}", logged,
        f"the error log holds {text!r} {page.described(count)} times, expected at least {times}: "
        f"{page.described(ERROR_LOG)}")
    results.check_value(page, f"One toast from {name}", TOASTS, [toast])
    page.save_screenshot(name)


# Checks that the app starts again after each of USER_RELOADS, that each gives one more document under the service
# worker, which is the last one, and that .NET starts after the last of them, a hard one. The page ran RECORD_LOADS.
def check_user_reloads(page, results):
    wait_for_start(page)

    for number, (name, reload) in enumerate(USER_RELOADS, start=1):
        restarted = restarts(page, reload)
        loads = loads_of(page)
        results.check(f"Start after {name}", restarted and loads.count(True) == number + 1 and loads[-1],
            f"the app runs: {restarted}, whether each document so far was isolated: {loads}, expected {number + 1} "
            f"isolated ones, one of them the last")

        if not restarted:
            return

    check_dotnet_starts(page, results, ".NET after a hard reload")


# Checks that the app runs on a page that cannot run .NET, that the toast and the others are its only ones and that a
# warning in the console holds the reason.
def check_without_isolation(page, results, name, toast, reason, others=()):
    started = starts(page)
    shown = page.waits_for(f"{TOASTS}.sort()", sorted([toast, *others]))
    warnings = page.messages("warning")
    isolated = page.described("crossOriginIsolated")
    page.save_screenshot(name)
    results.check(name, started and shown and isolated == "False" and any(reason in text for text in warnings),
        f"the app runs: {started}, isolated: {isolated}, toasts: {page.described(TOASTS)}, the console warnings: "
        f"{warnings}, expected the toasts {[toast, *others]} and a warning with {reason!r}")


# Checks that the app starts without .NET once the page, whose service worker isolates no page, stopped its reloads at
# RELOAD_LIMIT. The page ran RECORD_LOADS, as did the page before it that has the browser remember the game files.
def check_reload_limit(page, results):
    check_without_isolation(page, results, "Start at the reload limit", RELOAD_LIMIT_TOAST, RELOAD_LIMIT_REASON)
    loads = loads_of(page)
    results.check("Reloads stop at the limit", loads == [False] * (RELOAD_LIMIT + 2),
        f"whether each load was isolated: {loads}, expected that of the page before the app, one load and "
        f"{RELOAD_LIMIT} reloads that were not")


# Checks that the app starts without .NET on a server that refuses the script of the service worker, and that the error
# log holds the reason and an error of the page.
def check_failed_registration(page, results):
    check_without_isolation(page, results, "Start without a service worker", FAILED_WORKER_TOAST,
        FAILED_REGISTRATION_REASON)
    check_logged(page, results, "Error log entry with the reason of a start without .NET", FAILED_REGISTRATION_REASON)
    page.value(meet_error(PAGE_ERROR))
    check_logged(page, results, "Error log entry from an error without .NET", PAGE_ERROR)


# Checks that the app starts without .NET in a browser that blocks the storage, that this browser does block it, without
# which that start would prove nothing, that the console holds the error of the settings, and that the app takes a
# dropped file for this visit.
def check_blocked_storage(page, results):
    check_without_isolation(page, results, "Start with blocked storage", BLOCKED_TOAST, BLOCKED_STORAGE_REASON,
        [missing_file_toast(name) for name in PLANTED_FILES.values()])
    answer = page.described(STORAGE_ACCESS)
    results.check("Storage blocked by the browser", BLOCKED_ERROR in answer, f"{STORAGE_ACCESS} gives {answer}")
    errors = page.messages("error")
    results.check("Blocked settings in the console", any(UNREAD_SETTINGS in text for text in errors),
        f"the console errors: {errors}, expected with {UNREAD_SETTINGS!r}")
    check_unkept_drop(page, results)


# Checks that the app starts again with an error log that fills the storage, that the next error cuts the log to its
# newest part so that a chosen language can be saved, and that the app logs again after a write that the browser
# refused. The page ran COUNT_REFUSED_WRITES.
def check_full_storage(page, results):
    wait_for_start(page)
    length = page.value(fill_storage(ERROR_LOG_KEY))
    restarted = restarts(page)
    results.check("Start with full storage", restarted, f"an error log of {length} characters fills the storage")

    if not restarted:
        return

    page.value(meet_error(FIRST_ERROR))
    log = stored(ERROR_LOG_KEY)
    cut = page.waits_for(f"{log}.length <= {LONGEST_LOG} && {log}.includes({json.dumps(FIRST_ERROR)})", True,
        LOG_SECONDS)
    results.check("Error log cut to its newest part", cut,
        f"the log holds {page.value(f'{log}.length')} characters and ends with "
        f"{page.value(f'{log}.slice(-{SHOWN_LOG})')!r}")
    choose_second_language(page)
    saved = page.waits_for(f"{stored(SETTINGS_KEY)}.includes({json.dumps(SAVED_LANGUAGE)})", True)
    results.check("Language saved after a full error log", saved,
        f"the settings are {page.value(stored(SETTINGS_KEY))!r}")
    check_refused_log(page, results)


# Empties the error log, fills the storage under a key of another page, makes the page meet an error whose log entry the
# browser then refuses, frees the storage and checks that the log takes the next error.
def check_refused_log(page, results):
    page.value(f"localStorage.removeItem({json.dumps(ERROR_LOG_KEY)})")
    page.value(fill_storage(OTHER_KEY))
    refused = page.value(REFUSED_WRITES)
    page.value(meet_error(REFUSED_ERROR))
    was_refused = page.waits_for(f"{REFUSED_WRITES} > {refused}", True)
    page.value(f"localStorage.removeItem({json.dumps(OTHER_KEY)})")
    page.value(meet_error(LAST_ERROR))
    log = stored(ERROR_LOG_KEY)
    logged = page.waits_for(f"{log}.includes({json.dumps(LAST_ERROR)})", True, LOG_SECONDS)
    holds_refused = page.value(f"{log}.includes({json.dumps(REFUSED_ERROR)})")
    results.check("Error log after a refused write", was_refused and logged and not holds_refused,
        f"the browser refused a write: {was_refused}, the log holds the error of that write: {holds_refused}, and the "
        f"next error: {logged}")
