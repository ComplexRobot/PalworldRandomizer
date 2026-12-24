# Serves the published browser app from .publish/Browser/wwwroot under the subpath /PalworldRandomizer/ of web servers
# on 127.0.0.1, the second of which answers 404 for the service worker's script, and drives headless Chromium over the
# DevTools protocol on a pipe. Each case runs in a browser context of its own:
# - start: the app starts under the subpath of the first server, which shows usable controls and a closed splash within
#   60 seconds with nothing in the error log, its accessibility tree starts with the tab strip's named tab list and tab
#   and then the strip's buttons, the page is cross-origin isolated, the service worker's scope is the subpath, the
#   error log holds an entry after the page met an error, the app starts again after a reload, and the keyboard reaches
#   and uses each control of the tab strip;
# - start, also: the tree holds the language button and the settings button after the tab strip's list, then the page as
#   a tab panel with the name of its tab, and the error log an entry after the browser refuses the settings write of a
#   language chosen in the language list;
# - languages: the language list and the settings button work by keyboard, the open list has its layout, and a chosen
#   language is still there after a reload, as browser_languages.py checks. The page states its language, the list
#   opens at the current one, and it keeps its place in a web view without position-area;
# - history: a right-click on the back or the forward button lists the entries that way, and the lists work by mouse and
#   keyboard, as browser_history.py checks;
# - pages: the New Tab page lists, searches and opens the pages, the app sets the title of the window, the page below
#   the tabs is that of the selected one, the errors of the page show toasts, and the Settings page loads the licenses
#   once the user opens them, as browser_pages.py checks;
# - tab strip: the tabs wrap onto more rows right above the page, a drag moves a tab across the rows, the first row
#   keeps clear of its ends in a narrow window, the tabs reach the top edge, a double click on an X closes one tab, a
#   contrast theme marks the selected tab, a finger hits the X beside it too, and a close by the mouse gives the focus
#   to no other control, as browser_strip.py checks;
# - text size: the page grows with the text size of the browser, a narrow window cuts nothing, two long titles that
#   begin alike show whole, and of ten messages the newest shows and the others are in reach, as browser_text_size.py
#   checks;
# - start without .NET: the app on the third server, which holds back the script that starts .NET, adds a tab on a click
#   on the plus, and once the server sends the script, the error log holds an error that the page met before;
# - user reload: the app starts again after each of several hard reloads and an ordinary one;
# - full storage: the app starts with an error log that fills the storage, cuts the log and saves a setting, and its C#
#   part logs on after a write that the browser refused;
# - reload limit: the page on the fourth server, whose service worker isolates no page, stops its reloads at the limit
#   and starts the app without .NET;
# - failed registration: the page on the second server starts the app without .NET;
# - blocked storage: a second Chromium, which blocks the storage of every site, starts the app without .NET.
# browser_starts.py holds the checks of the last five cases. A page without .NET tells the user so in a toast.
# Then every request that reached a server or left a page lies under the subpath, and no page threw an uncaught error.
# Runs with .github/checks/platform-tests on PYTHONPATH, whose package browsers holds the web server.
# Runs every check, prints each failure by name, saves a screenshot of the started app, of each control of the tab strip
# with the keyboard focus, of the strip in rows, of the New Tab page, of the toasts and of the page of each failed case
# to $RUNNER_TEMP/browser-screenshots and prints Chromium's log, and exits 1 when a check failed.
import base64
import fcntl
import functools
import io
import json
import os
import select
import subprocess
import sys
import tempfile
import threading
import time

import browser_history
import browser_languages
import browser_pages
import browser_starts
import browser_strip
import browser_text_size
from browsers.publication_handler import SUBPATH, PublicationHandler
from browsers.publication_server import PUBLICATION, PublicationServer

SERVICE_WORKER = "IsolationWorker.js"
DOTNET_SCRIPT = "dotnet.js"
TEMP = os.environ["RUNNER_TEMP"]
SCREENSHOTS = os.path.join(TEMP, "browser-screenshots")
CHROMIUM_LOG = os.path.join(TEMP, "chromium-subpath.txt")
BLOCKED_CHROMIUM_LOG = os.path.join(TEMP, "chromium-blocked-storage.txt")

# A service worker that becomes active and answers no request, so that it isolates no page.
IDLE_WORKER = b"addEventListener('install', () => skipWaiting());"

# The file with the preferences of the one profile in a folder of Chromium's user data.
PREFERENCES_FILE = os.path.join("Default", "Preferences")

# The lowest file descriptor that the ends of the pipes to and from Chromium are moved to, above the 3 and 4 that
# Chromium reads and writes the protocol on.
FIRST_PIPE_DESCRIPTOR = 10

# The seconds to wait for a reply to a command after the first, for the app to start, for a message or an element to
# show, between two looks and after each step of a click.
COMMAND_SECONDS = 30
START_SECONDS = 60
MESSAGE_SECONDS = 20
POLL_SECONDS = 1
CLICK_SECONDS = 0.5

# The seconds to wait for the reply to the first command, which includes the time Chromium takes to start. The limit
# only ends a hang.
CHROMIUM_START_SECONDS = 300

# The message of the EOFError for a pipe that Chromium closed, found on reading or on writing.
CLOSED_PIPE = "Chromium closed its pipe"

# The size of the page in CSS pixels.
PAGE_WIDTH = 1280
PAGE_HEIGHT = 800

# What the console of a page without .NET names as the reason: too many reloads, the answer 404 for the script of the
# service worker and, in the words of Chromium, a profile that blocks the storage.
RELOAD_LIMIT_REASON = f"The page reloaded {browser_starts.RELOAD_LIMIT} times and is still not cross-origin isolated."
FAILED_REGISTRATION_REASON = "(404)"
BLOCKED_STORAGE_REASON = "The user denied permission to use Service Worker"

# The start of the keys of the settings in local storage, and the text of the error that the start case makes the
# browser throw for a settings write.
SETTINGS_KEY_START = "Palworld-Randomizer/Config/"
REFUSED_WRITE = "The browser check refuses this settings write."

# The text of the error that a case makes the page meet.
PAGE_ERROR = "The browser check makes the page meet this error."

# Whether the app runs: the splash screen is closed, and the page shows an enabled button of the app that takes input.
STARTED = ("document.querySelector('.splash.splash-close') !== null && [...document.querySelectorAll('#app button')]"
    ".some(button => !button.disabled && button.closest('[inert]') === null && button.getClientRects().length > 0)")

# The controls that the accessibility tree of the started app holds first, each as its role, its name, whether it is
# the selected tab, and whether it lies in the tab list, but not in a tab. ARIA allows only tabs in a tab list.
STRIP_CONTROLS = [("tablist", "Open tabs", False, False), ("tab", "New Tab", True, True),
    ("button", "Close tab New Tab", False, False), ("button", "New tab", False, False),
    ("button", "Language", False, False), ("button", "Settings", False, False), ("tabpanel", "New Tab", False, False)]
CONTROL_ROLES = {role for role, _, _, _ in STRIP_CONTROLS}

# The state of the tab strip: the place of the control with the keyboard focus among its tabs and buttons, how many tabs
# it holds, the place of the selected tab, and whether the browser shows the focus.
STRIP_STATE = """(() => {
    const controls = [...document.querySelectorAll('[role="tablist"] button')];
    const tabs = controls.filter(control => control.role === 'tab');
    const focused = document.activeElement;
    return [controls.indexOf(focused), tabs.length, tabs.findIndex(tab => tab.ariaSelected === 'true'),
        focused.matches(':focus-visible')];
})()"""

# The plus, the last button of the tab strip.
PLUS = "[...document.querySelectorAll('[role=\"tablist\"] button')].at(-1)"

# The code and the text of each key that the cases press, and the modifier flag of the Shift key.
KEYS = {"Tab": (9, ""), "Enter": (13, "\r"), "Escape": (27, ""), "Space": (32, " "), "ArrowLeft": (37, ""),
    "ArrowDown": (40, ""), "Delete": (46, "")}
SHIFT = 8

# The key presses of the keyboard case, from a strip with one tab and no focus: the key, its modifier flags, the state
# of the strip after it and the name of the screenshot of that state, if any. They pass the tab, its close button and
# the plus, add a second tab, go back to the first one, select it and close it, which leaves an Undo item in its place.
# Then they bring the tab back with that item, which gives the tab the focus, and go to the second tab. The Tab key goes
# from there to the plus, past the close button of a tab that is not selected, and back to that of the selected tab,
# which closes its tab and gives the focus to the other one.
KEY_PRESSES = [("Tab", 0, [0, 1, 0, True], "Focused-tab"), ("Tab", 0, [1, 1, 0, True], "Focused-close-button"),
    ("Tab", 0, [2, 1, 0, True], "Focused-plus"), ("Enter", 0, [4, 2, 1, True], None),
    ("Tab", SHIFT, [3, 2, 1, True], None), ("Tab", SHIFT, [2, 2, 1, True], None),
    ("ArrowLeft", 0, [0, 2, 1, True], None), ("Enter", 0, [0, 2, 0, True], None), ("Delete", 0, [1, 1, 0, True], None),
    ("Tab", SHIFT, [0, 1, 0, True], None), ("Enter", 0, [0, 2, 0, True], None), ("ArrowLeft", 0, [2, 2, 0, True], None),
    ("Tab", 0, [4, 2, 0, True], None), ("Tab", SHIFT, [1, 2, 0, True], None), ("Enter", 0, [1, 1, 0, True], None)]

# The state of the strip after a click of the mouse on the plus that follows the key presses: the search box of the new
# page has the focus.
STATE_AFTER_CLICK = [-1, 2, 1, True]

# The scope of the service worker that controls the page, or null.
SERVICE_WORKER_SCOPE = "navigator.serviceWorker.getRegistration().then(registration => registration?.scope ?? null)"

# The state of the page's start: its isolation, its service worker, its reload count and the files it loaded.
PAGE_STATE = ("JSON.stringify({ isolated: crossOriginIsolated, "
    "controlled: navigator.serviceWorker.controller !== null, "
    "reloads: history.state, ready: document.readyState, "
    "loaded: performance.getEntriesByType('resource').map(entry => entry.name.split('/').pop()) })")

# The mark set on the page before a reload, which the reloaded page no longer holds.
RELOAD_MARK = "browserCheckBeforeReload"

# The error log, or null.
ERROR_LOG = f"localStorage.getItem({json.dumps(browser_starts.ERROR_LOG_KEY)})"

# Makes the page meet PAGE_ERROR as an error that no script handled, which Chromium does not log.
MEET_ERROR = f"dispatchEvent(new ErrorEvent('error', {{ error: new Error({json.dumps(PAGE_ERROR)}) }}))"


# The point in the middle of the element that the expression gives, or null while it gives none or one without a box.
def middle_of(element):
    return (f"(element => {{ const box = element?.getBoundingClientRect(); "
        f"return box && box.width > 0 && box.height > 0 ? [box.x + box.width / 2, box.y + box.height / 2] : null; "
        f"}})({element})")


# Run before every document of the start case: makes local storage throw REFUSED_WRITE for every settings write.
REFUSE_SETTINGS_WRITES = f"""{{
    const setItem = Storage.prototype.setItem;
    Storage.prototype.setItem = function (key, value) {{
        if (key.startsWith({json.dumps(SETTINGS_KEY_START)})) {{
            throw new Error({json.dumps(REFUSED_WRITE)});
        }}
        setItem.call(this, key, value);
    }};
}}"""


class DevToolsError(Exception):
    pass


# Answers as PublicationHandler does, but sends the script that starts .NET only once the event is set.
class HeldDotnetHandler(PublicationHandler):
    def __init__(self, released, *arguments, **options):
        self._released = released
        super().__init__(*arguments, **options)

    def send_file(self):
        if os.path.basename(self.path) == DOTNET_SCRIPT:
            self._released.wait()

        return super().send_file()


# Answers as PublicationHandler does, but sends IDLE_WORKER in the place of the service worker's script.
class IdleWorkerHandler(PublicationHandler):
    def send_file(self):
        if os.path.basename(self.path) != SERVICE_WORKER:
            return super().send_file()

        self.send_response(200)
        self.send_header("Content-Type", "text/javascript")
        self.send_header("Content-Length", str(len(IDLE_WORKER)))
        self.end_headers()
        return io.BytesIO(IDLE_WORKER)


# A file descriptor that the pipe end moves to, at FIRST_PIPE_DESCRIPTOR or above and closed on exec.
def moved_up(descriptor):
    moved = fcntl.fcntl(descriptor, fcntl.F_DUPFD, FIRST_PIPE_DESCRIPTOR)
    os.set_inheritable(moved, False)
    os.close(descriptor)
    return moved


# A new folder for the user data of Chromium, whose one profile has the preferences.
def user_data(preferences):
    folder = tempfile.mkdtemp(dir=TEMP)
    file_name = os.path.join(folder, PREFERENCES_FILE)
    os.makedirs(os.path.dirname(file_name))

    with open(file_name, "w", encoding="utf-8") as file:
        json.dump(preferences, file)

    return folder


# Headless Chromium on a DevTools pipe, with the further arguments and every event it sent kept in events. Writes its
# log to the file log_name.
class Chromium:
    def __init__(self, log_name, *arguments):
        to_chromium_read, to_chromium = (moved_up(end) for end in os.pipe())
        from_chromium, from_chromium_write = (moved_up(end) for end in os.pipe())
        self.log_name = log_name
        self._log = open(log_name, "w")
        self._process = subprocess.Popen(
            ["bash", "-c", 'exec "${@:3}" 3<&"$1" 4>&"$2"', "bash", str(to_chromium_read), str(from_chromium_write),
                "chromium", "--headless", "--no-sandbox", "--enable-logging=stderr", "--remote-debugging-pipe",
                *arguments],
            pass_fds=(to_chromium_read, from_chromium_write), stderr=self._log)
        os.close(to_chromium_read)
        os.close(from_chromium_write)
        self._to_chromium = to_chromium
        self._from_chromium = from_chromium
        self._received = b""
        self._last_command = 0
        self.events = []

    # Sends one command, to the page of the session when one is given, and returns its result. Keeps the events that
    # arrive before the reply. Fails with DevToolsError when Chromium answers with an error, with TimeoutError when no
    # reply comes in CHROMIUM_START_SECONDS for the first command or in COMMAND_SECONDS for a later one and with
    # EOFError when Chromium is gone.
    def send(self, method, params=None, session=None):
        self._last_command += 1
        command = {"id": self._last_command, "method": method, "params": params or {}}

        if session:
            command["sessionId"] = session

        try:
            os.write(self._to_chromium, json.dumps(command).encode() + b"\0")
        except BrokenPipeError as error:
            raise EOFError(CLOSED_PIPE) from error

        seconds = CHROMIUM_START_SECONDS if self._last_command == 1 else COMMAND_SECONDS
        deadline = time.monotonic() + seconds

        while True:
            message = self._receive(deadline)

            if message.get("id") != command["id"]:
                self.events.append(message)
                continue

            if "error" in message:
                raise DevToolsError(f"{method}: {message['error'].get('message')}")

            return message["result"]

    def _receive(self, deadline):
        while b"\0" not in self._received:
            left = deadline - time.monotonic()

            if left <= 0 or not select.select([self._from_chromium], [], [], left)[0]:
                raise TimeoutError("Chromium sent no reply in time")

            chunk = os.read(self._from_chromium, 1 << 16)

            if not chunk:
                raise EOFError(CLOSED_PIPE)

            self._received += chunk

        message, self._received = self._received.split(b"\0", 1)
        return json.loads(message)

    # The parameters of each event of the method, from every page or from the page of the session.
    def events_of(self, method, session=None):
        return [event["params"] for event in self.events
            if event.get("method") == method and session in (None, event.get("sessionId"))]

    def stop(self):
        try:
            self.send("Browser.close")
        except (DevToolsError, TimeoutError, EOFError):
            self._process.kill()

        self._process.wait()
        self._log.close()


# A page in a browser context of its own, the size of PAGE_WIDTH by PAGE_HEIGHT, that runs the script before every
# document when one is given.
class Page:
    def __init__(self, chromium, script=None):
        self._chromium = chromium
        context = chromium.send("Target.createBrowserContext")["browserContextId"]
        target = chromium.send("Target.createTarget", {"url": "about:blank", "browserContextId": context})
        attached = chromium.send("Target.attachToTarget", {"targetId": target["targetId"], "flatten": True})
        self.session = attached["sessionId"]

        for method in ("Runtime.enable", "Network.enable", "Page.enable"):
            self.send(method)

        self.set_size(PAGE_WIDTH, PAGE_HEIGHT)

        if script:
            self.send("Page.addScriptToEvaluateOnNewDocument", {"source": script})

    def send(self, method, params=None):
        return self._chromium.send(method, params, self.session)

    # Gives the page the size in CSS pixels.
    def set_size(self, width, height):
        self.send("Emulation.setDeviceMetricsOverride",
            {"width": width, "height": height, "deviceScaleFactor": 1, "mobile": False})

    def open(self, address):
        self.send("Page.navigate", {"url": address})

    # Makes the page as high as the pixels, by default PAGE_HEIGHT, and PAGE_WIDTH wide.
    def set_height(self, height=PAGE_HEIGHT):
        self.send("Emulation.setDeviceMetricsOverride",
            {"width": PAGE_WIDTH, "height": height, "deviceScaleFactor": 1, "mobile": False})

    # The value of the expression in the page, awaited when it is a promise. Fails with DevToolsError when it throws.
    def value(self, expression):
        result = self.send("Runtime.evaluate", {"expression": expression, "returnByValue": True, "awaitPromise": True})

        if "exceptionDetails" in result:
            raise DevToolsError(f"{expression}: {result['exceptionDetails'].get('exception', {}).get('description')}")

        return result["result"].get("value")

    # The value of the expression as value() gives it, or the error that value() fails with.
    def value_or_error(self, expression):
        try:
            return self.value(expression)
        except DevToolsError as error:
            return error

    # Whether the expression gives the value within the seconds. Looks once every POLL_SECONDS, and counts a look that
    # fails, such as one during a reload, as a miss.
    def waits_for(self, expression, value, seconds):
        deadline = time.monotonic() + seconds

        while time.monotonic() < deadline:
            try:
                if self.value(expression) == value:
                    return True
            except DevToolsError:
                pass

            time.sleep(POLL_SECONDS)

        return False

    # Moves the mouse to the point, presses and releases its left button there, and waits CLICK_SECONDS for the app
    # to draw what the click changed.
    def click(self, x, y):
        for kind, buttons in (("mouseMoved", 0), ("mousePressed", 1), ("mouseReleased", 0)):
            self.send_mouse(kind, x, y, buttons)
            time.sleep(CLICK_SECONDS)

    # Sends the event of the mouse at the point with its left button, where buttons is 1 while that button is down and
    # clicks is 2 for the second click of a double click.
    def send_mouse(self, kind, x, y, buttons, clicks=1):
        self.send("Input.dispatchMouseEvent",
            {"type": kind, "x": x, "y": y, "button": "left", "buttons": buttons, "clickCount": clicks})

    # Presses and releases the key of KEYS with the modifier flags.
    def press_key(self, key, modifiers):
        code, text = KEYS[key]
        event = {"key": " " if key == "Space" else key, "code": key, "windowsVirtualKeyCode": code,
            "modifiers": modifiers}
        self.send("Input.dispatchKeyEvent", {**event, "type": "keyDown", "text": text})
        self.send("Input.dispatchKeyEvent", {**event, "type": "keyUp"})

    # Clicks the middle of the element that the expression gives once it shows within the seconds, and gives whether it
    # showed.
    def click_element(self, element, seconds):
        deadline = time.monotonic() + seconds

        while time.monotonic() < deadline:
            point = self.value_or_error(middle_of(element))

            if isinstance(point, list):
                self.click(*point)
                return True

            time.sleep(POLL_SECONDS)

        return False

    def save_screenshot(self, name):
        data = self.send("Page.captureScreenshot", {"format": "png"})["data"]
        os.makedirs(SCREENSHOTS, exist_ok=True)

        with open(os.path.join(SCREENSHOTS, f"{name}.png"), "wb") as file:
            file.write(base64.b64decode(data))

    # The text of each message of the page in the console with the type, such as warning.
    def messages(self, message_type):
        return [" ".join(str(argument.get("value")) for argument in call["args"])
            for call in self._chromium.events_of("Runtime.consoleAPICalled", self.session)
            if call["type"] == message_type]


# The checks that ran, each by name with whether it passed and what it found.
class Results:
    def __init__(self):
        self.failed = []

    def check(self, name, passed, found):
        if passed:
            print(f"Passed: {name}: {found}")
        else:
            print(f"::error::{name}: {found}")
            self.failed.append(name)


# The names of the start check and of the checks of the start case that need the app to run.
START_CHECK = "Browser start"
ERROR_LOG_CHECK = "Error log entry from an error of the page"
REFUSED_WRITE_CHECK = "Error log entry from a reported error"
RELOAD_CHECK = "Start after a reload"
KEYBOARD_CHECK = "Tab strip by keyboard"


# The start case: starts the app under the subpath and checks the isolation and the service worker's scope, then the
# error log and a second start once the app runs.
def check_start(chromium, server, results):
    page = Page(chromium, REFUSE_SETTINGS_WRITES)
    page.open(server.address)
    started = page.waits_for(STARTED, True, START_SECONDS)
    logged = page.value_or_error(ERROR_LOG)
    results.check(START_CHECK, started and logged is None,
        f"the page at {server.address} {'shows' if started else 'still does not show'} usable controls and a closed "
        f"splash screen after up to {START_SECONDS} s, and the error log holds {logged!r}")
    isolated = page.value_or_error("crossOriginIsolated")
    results.check("Cross-origin isolation", isolated is True, f"crossOriginIsolated is {isolated}")
    scope = page.value_or_error(SERVICE_WORKER_SCOPE)
    results.check("Service worker scope", scope == server.address,
        f"the scope is {scope}, and the subpath {server.address}")

    if not started:
        for name in (ERROR_LOG_CHECK, REFUSED_WRITE_CHECK, RELOAD_CHECK, KEYBOARD_CHECK):
            results.check(name, False, "not run, because the app did not start")

        return page

    page.save_screenshot("Started")
    controls = accessible_controls(page)
    results.check("Accessible tab strip and page", controls[:len(STRIP_CONTROLS)] == STRIP_CONTROLS,
        f"the accessibility tree holds {controls}")
    check_error_log(page, results)
    check_refused_write(page, results)
    check_reload(page, server, results)
    check_keyboard(page, results)
    return page


# The controls with a role of CONTROL_ROLES in Chromium's accessibility tree of the page, depth first, as STRIP_CONTROLS
# gives them.
def accessible_controls(page):
    nodes = {node["nodeId"]: node for node in page.send("Accessibility.getFullAXTree")["nodes"]}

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


# Whether the app runs again after the page reloads. Its script reloads it, or, when without_cache is given, the browser
# does, without its cache and the service worker when that is True.
def restarts(page, without_cache=None):
    page.value(f"globalThis.{RELOAD_MARK} = true")

    if without_cache is None:
        page.value("setTimeout(() => location.reload())")
    else:
        page.send("Page.reload", {"ignoreCache": without_cache})

    return page.waits_for(f"globalThis.{RELOAD_MARK} === undefined && {STARTED}", True, START_SECONDS)


# Checks that the app runs again after a reload. When it does not, prints the state of the page and the requests that
# reached the server after the reload.
def check_reload(page, server, results):
    requested = len(server.paths)
    restarted = restarts(page)
    results.check(RELOAD_CHECK, restarted, "the app started again" if restarted else
        f"the app did not start again, with the page {page.value(PAGE_STATE)} and the requests "
        f"{server.paths[requested:]}")


# Makes the key presses of KEY_PRESSES on the reloaded page and then clicks the plus with the mouse. Fails at the first
# one that does not bring the strip into its state.
def check_keyboard(page, results):
    page.send("Emulation.setFocusEmulationEnabled", {"enabled": True})

    for key, modifiers, state, screenshot in KEY_PRESSES:
        page.press_key(key, modifiers)

        if not strip_reaches(page, state, f"{'Shift+' if modifiers else ''}{key}", results):
            return

        if screenshot:
            page.save_screenshot(screenshot)

    page.click_element(PLUS, MESSAGE_SECONDS)

    if strip_reaches(page, STATE_AFTER_CLICK, "the click on the plus", results):
        results.check(KEYBOARD_CHECK, True, f"the strip went through each state up to {STATE_AFTER_CLICK}")


# Whether the tab strip gets into the state, and a failed check that names the action before it when it does not.
def strip_reaches(page, state, action, results):
    reached = page.waits_for(f"JSON.stringify({STRIP_STATE})", json.dumps(state, separators=(",", ":")),
        MESSAGE_SECONDS)

    if not reached:
        results.check(KEYBOARD_CHECK, False,
            f"after {action} the strip is in the state {page.value_or_error(STRIP_STATE)} and not {state}")

    return reached


# Makes the page meet an error and waits for the error log to hold it, which .NET writes once it has loaded.
def check_error_log(page, results):
    page.value(MEET_ERROR)
    check_logged(page, results, ERROR_LOG_CHECK, PAGE_ERROR)


# Chooses the second language of the language list, whose settings write the browser refuses, and waits for the error
# log to hold the refused write's error. Fails when the language button or the row does not show.
def check_refused_write(page, results):
    missing = browser_languages.choose_second_language(page)

    if missing:
        results.check(REFUSED_WRITE_CHECK, False, f"the page does not show {missing}")
    else:
        check_logged(page, results, REFUSED_WRITE_CHECK, REFUSED_WRITE)


# Checks under the name that the error log holds the text of the error once .NET has loaded.
def check_logged(page, results, name, text):
    logged = page.waits_for(f"{ERROR_LOG}?.includes({json.dumps(text)}) ?? false", True, START_SECONDS)
    results.check(name, logged, f"the error log holds {json.dumps(page.value(ERROR_LOG))}")


# The tab strip case: checks the rows of the strip and the dragging of tabs once the app runs.
def check_tab_strip(chromium, server, results):
    page = Page(chromium)
    page.open(server.address)

    if page.waits_for(STARTED, True, START_SECONDS):
        browser_strip.check_strip(page, results)
    else:
        results.check("Tab strip", False, "not run, because the app did not start")

    return page


# The pages case: checks the New Tab page, the title of the window, the opened pages and the toasts once the app runs,
# on a page whose title a script changed before the app started.
def check_pages(chromium, server, results):
    page = Page(chromium, browser_pages.CHANGE_TITLE)
    page.open(server.address)

    if page.waits_for(STARTED, True, START_SECONDS):
        browser_pages.check_pages(page, results)
    else:
        results.check("Pages", False, "not run, because the app did not start")

    return page


# The text size case: checks the sizes, a narrow window, long titles and many messages once the app runs.
def check_text_size(chromium, server, results):
    page = Page(chromium)
    page.open(server.address)

    if page.waits_for(STARTED, True, START_SECONDS):
        browser_text_size.check_text_size(page, results)
    else:
        results.check("Text size", False, "not run, because the app did not start")

    return page


# The history case: checks the back and forward buttons and their lists once the app runs.
def check_history(chromium, server, results):
    page = Page(chromium)
    page.open(server.address)

    if page.waits_for(STARTED, True, START_SECONDS):
        browser_history.check_history(page, results)
    else:
        results.check("History", False, "not run, because the app did not start")

    return page


# The languages case: checks the language list, the settings button and the saved language once the app runs.
def check_languages(chromium, server, results):
    page = Page(chromium)
    page.open(server.address)

    if page.waits_for(STARTED, True, START_SECONDS):
        browser_languages.check_languages(page, results, restarts)
    else:
        results.check("Languages", False, "not run, because the app did not start")

    return page


# The case of the start without .NET: checks on the server, which holds back the script that starts .NET until released
# is set, that the page adds a tab all the same, and that the error log then holds an error the page met before.
def check_without_dotnet(chromium, server, released, results):
    page = Page(chromium)
    page.open(server.address)
    started = page.waits_for(STARTED, True, START_SECONDS)
    clicked = started and page.click_element(PLUS, MESSAGE_SECONDS)
    added = clicked and page.waits_for(f"{STRIP_STATE}[1]", 2, MESSAGE_SECONDS)
    held = [path for path in server.paths if os.path.basename(path.split("?", 1)[0]) == DOTNET_SCRIPT]
    results.check("Usable before .NET has loaded", added and len(held) > 0,
        f"the strip is in the state {page.value_or_error(STRIP_STATE)} after a click on the plus, while the server "
        f"holds back {held}")
    page.value(MEET_ERROR)
    released.set()
    check_logged(page, results, "Error log entry from an error before .NET has loaded", PAGE_ERROR)
    return page


# The user reload case: checks the starts after reloads by the user once the app runs.
def check_user_reloads(chromium, server, results):
    page = Page(chromium, browser_starts.RECORD_LOADS)
    page.open(server.address)

    if page.waits_for(STARTED, True, START_SECONDS):
        browser_starts.check_user_reloads(page, results, restarts)
    else:
        results.check("User reloads", False, "not run, because the app did not start")

    return page


# The full storage case: checks the app with a full storage once it runs.
def check_full_storage(chromium, server, results):
    page = Page(chromium, browser_starts.COUNT_REFUSED_WRITES)
    page.open(server.address)

    if page.waits_for(STARTED, True, START_SECONDS):
        browser_starts.check_full_storage(page, results, restarts, browser_languages.choose_second_language,
            START_SECONDS)
    else:
        results.check("Full storage", False, "not run, because the app did not start")

    return page


# The reload limit case, on the server whose service worker isolates no page.
def check_reload_limit(chromium, server, results):
    page = Page(chromium, browser_starts.RECORD_LOADS)
    page.open(server.address)
    browser_starts.check_without_isolation(page, results, "Start at the reload limit", STARTED, START_SECONDS,
        RELOAD_LIMIT_REASON)
    browser_starts.check_reload_limit(page, results)
    return page


# The failed registration case, on the server that refuses the script of the service worker.
def check_failed_registration(chromium, server, results):
    page = Page(chromium)
    page.open(server.address)
    browser_starts.check_without_isolation(page, results, "Start without a service worker", STARTED, START_SECONDS,
        FAILED_REGISTRATION_REASON)
    return page


# The blocked storage case, in the Chromium that blocks the storage.
def check_blocked_storage(chromium, server, results):
    page = Page(chromium)
    page.open(server.address)
    browser_starts.check_without_isolation(page, results, "Start with blocked storage", STARTED, START_SECONDS,
        BLOCKED_STORAGE_REASON)
    browser_starts.check_blocked_access(page, results)
    return page


# Checks that every request that reached a server or left a page lies under the subpath of its server.
def check_requests(chromiums, servers, results):
    outside = [path for server in servers for path in server.paths if not path.startswith(SUBPATH)]
    addresses = tuple(server.address for server in servers)
    requested = [event["request"]["url"] for chromium in chromiums
        for event in chromium.events_of("Network.requestWillBeSent")]
    outside += [url for url in requested if not url.startswith(addresses + ("data:", "blob:"))]
    count = sum(len(server.paths) for server in servers)
    results.check("Every request under the subpath", not outside,
        f"{count} requests reached the servers, and these lie outside the subpath: {outside}")


# Checks that no page threw an uncaught error and that no log of Chromium reports one.
def check_uncaught(chromiums, results):
    thrown = [event["exceptionDetails"].get("exception", {}).get("description") or event["exceptionDetails"]["text"]
        for chromium in chromiums for event in chromium.events_of("Runtime.exceptionThrown")]

    for chromium in chromiums:
        with open(chromium.log_name, encoding="utf-8", errors="replace") as log:
            thrown += [line.strip() for line in log if "Uncaught" in line]

    results.check("No uncaught error", not thrown, f"uncaught errors: {thrown}")


# Runs the case, keeps a failure of the protocol as a failed check of the case and saves a screenshot of its page
# when one of its checks failed.
def run_case(name, case, results):
    failed_before = len(results.failed)
    page = None

    try:
        page = case()
    except (DevToolsError, TimeoutError, EOFError) as error:
        results.check(name, False, f"the DevTools protocol failed: {error!r}")

    if page and len(results.failed) > failed_before:
        page.save_screenshot(name.replace(" ", "-"))


def main():
    dotnet_released = threading.Event()
    servers = [PublicationServer(PUBLICATION), PublicationServer(PUBLICATION, frozenset({SERVICE_WORKER})),
        PublicationServer(PUBLICATION, handler=functools.partial(HeldDotnetHandler, dotnet_released)),
        PublicationServer(PUBLICATION, handler=IdleWorkerHandler)]
    chromium = Chromium(CHROMIUM_LOG)
    blocked_chromium = Chromium(BLOCKED_CHROMIUM_LOG, f"--user-data-dir={user_data(browser_starts.BLOCKED_STORAGE)}")
    chromiums = [chromium, blocked_chromium]
    results = Results()

    try:
        run_case("Start case", lambda: check_start(chromium, servers[0], results), results)
        run_case("Tab strip case", lambda: check_tab_strip(chromium, servers[0], results), results)
        run_case("Pages case", lambda: check_pages(chromium, servers[0], results), results)
        run_case("Start without .NET", lambda: check_without_dotnet(chromium, servers[2], dotnet_released, results),
            results)
        run_case("Languages case", lambda: check_languages(chromium, servers[0], results), results)
        run_case("Text size case", lambda: check_text_size(chromium, servers[0], results), results)
        run_case("History case", lambda: check_history(chromium, servers[0], results), results)
        run_case("User reload case", lambda: check_user_reloads(chromium, servers[0], results), results)
        run_case("Full storage case", lambda: check_full_storage(chromium, servers[0], results), results)
        run_case("Reload limit case", lambda: check_reload_limit(chromium, servers[3], results), results)
        run_case("Failed registration case", lambda: check_failed_registration(chromium, servers[1], results), results)
        run_case("Blocked storage case", lambda: check_blocked_storage(blocked_chromium, servers[0], results), results)
        check_requests(chromiums, servers, results)
    finally:
        dotnet_released.set()

        for started_chromium in chromiums:
            started_chromium.stop()

        for server in servers:
            server.stop()

    check_uncaught(chromiums, results)

    if results.failed:
        print(f"::error::{len(results.failed)} failed checks of the browser app under a subpath: "
            f"{', '.join(results.failed)}")

        for ended_chromium in chromiums:
            print(f"Chromium's log {ended_chromium.log_name}:")

            with open(ended_chromium.log_name, encoding="utf-8", errors="replace") as log:
                print(log.read())

        sys.exit(1)

    print("The browser app ran under a subpath and passed every check.")


main()
