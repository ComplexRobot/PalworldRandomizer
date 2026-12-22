# Serves the published browser app from .publish/Browser/wwwroot under the subpath /PalworldRandomizer/ of two web
# servers on 127.0.0.1, the second of which answers 404 for the service worker's script, and drives headless Chromium
# over the DevTools protocol on a pipe. Each case runs in a browser context of its own:
# - start: the app starts under the subpath of the first server, which shows usable controls and a closed splash within
#   60 seconds with nothing in the error log, its accessibility tree starts with the tab strip's named tab list, tab and
#   buttons, the page is cross-origin isolated, the service worker's scope is the subpath, an icon put into the icon
#   store is still there after a reload, the error log holds an entry after the browser refuses the settings write of a
#   language chosen in the language list, and the keyboard reaches and uses each control of the tab strip;
# - reload limit: a page whose reload count already stands at the limit shows the reload-limit message;
# - failed registration: the page on the second server shows the failed-registration message.
# Then every request that reached a server or left a page lies under the subpath, and no page threw an uncaught error.
# Runs every check, prints each failure by name, saves a screenshot of the started app, of its open language list, of
# each control of the tab strip with the keyboard focus and of the page of each failed case to
# $RUNNER_TEMP/browser-screenshots and prints Chromium's log, and exits 1 when a check failed.
import base64
import fcntl
import functools
import http.server
import json
import os
import select
import subprocess
import sys
import threading
import time

PUBLICATION = ".publish/Browser/wwwroot"
SUBPATH = "/PalworldRandomizer/"
HOST = "127.0.0.1"
SERVICE_WORKER = "isolation-sw.js"
TEMP = os.environ["RUNNER_TEMP"]
SCREENSHOTS = os.path.join(TEMP, "browser-screenshots")
CHROMIUM_LOG = os.path.join(TEMP, "chromium-subpath.txt")

# The lowest file descriptor that the ends of the pipes to and from Chromium are moved to, above the 3 and 4 that
# Chromium reads and writes the protocol on.
FIRST_PIPE_DESCRIPTOR = 10

# The seconds to wait for a reply to one command, for the app to start, for a message or an element to show, between two
# looks and after each step of a click.
COMMAND_SECONDS = 30
START_SECONDS = 60
MESSAGE_SECONDS = 20
POLL_SECONDS = 1
CLICK_SECONDS = 0.5

# The size of the page in CSS pixels.
PAGE_WIDTH = 1280
PAGE_HEIGHT = 800

# The language button, the button outside every pop-up that shows a flag, and the second row of its open list,
# Español under English.
LANGUAGE_BUTTON = ("[...document.querySelectorAll('#app button')].find(button => "
    "button.querySelector('img[data-role=\"Flag\"]') !== null && button.closest('[data-shape=\"PopUp\"]') === null)")
SECOND_LANGUAGE = "document.querySelectorAll('[data-shape=\"PopUp\"]:popover-open [role=\"menuitem\"]')[1]"

# The reload count at which the page gives up, its key in session storage and the message it then shows.
RELOAD_LIMIT = 3
RELOAD_COUNT_KEY = "isolationReloads"
RELOAD_LIMIT_MESSAGE = f"The page reloaded {RELOAD_LIMIT} times and is still not cross-origin isolated."

# The start of the message the page shows when the service worker does not start.
FAILED_REGISTRATION_MESSAGE = "The service worker the app needs did not start: "

# The name and the bytes of the icon that the start case puts into the icon store.
ICON_NAME = "browser-check"
ICON_BYTES = bytes([137, 80, 78, 71])
ICON_DATA_URL = f"data:image/png;base64,{base64.b64encode(ICON_BYTES).decode()}"

# The key of the error log in local storage, the start of the keys of the settings files and the text of the error
# that the start case makes the browser throw for a settings write.
ERROR_LOG_KEY = "Palworld-Randomizer/error-log.txt"
SETTINGS_KEY_START = "Palworld-Randomizer/Config/"
REFUSED_WRITE = "The browser check refuses this settings write."

# Whether the app runs: the splash screen is closed, and the page shows an enabled button of the app that takes input.
STARTED = ("document.querySelector('.splash.splash-close') !== null && [...document.querySelectorAll('#app button')]"
    ".some(button => !button.disabled && button.closest('[inert]') === null && button.getClientRects().length > 0)")

# The controls that the accessibility tree of the started app holds first, each as its role, its name, whether it is
# the selected tab, and whether it lies in the tab list, but not in a tab.
STRIP_CONTROLS = [("tablist", "Open tabs", False, False), ("tab", "New Tab", True, True),
    ("button", "Close tab", False, True), ("button", "New tab", False, True), ("button", "Language", False, False),
    ("button", "Settings", False, False)]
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

# The code and the text of each key that the keyboard case presses, and the modifier flag of the Shift key.
KEYS = {"Tab": (9, ""), "Enter": (13, "\r"), "ArrowLeft": (37, ""), "Delete": (46, "")}
SHIFT = 8

# The key presses of the keyboard case, from a strip with one tab and no focus: the key, its modifier flags, the state
# of the strip after it and the name of the screenshot of that state, if any. They pass the tab, its close button and
# the plus, add a second tab, go back to the first one, select it and close it, which leaves an Undo item in its place.
KEY_PRESSES = [("Tab", 0, [0, 1, 0, True], "Focused-tab"), ("Tab", 0, [1, 1, 0, True], "Focused-close-button"),
    ("Tab", 0, [2, 1, 0, True], "Focused-plus"), ("Enter", 0, [4, 2, 1, True], None),
    ("Tab", SHIFT, [3, 2, 1, True], None), ("Tab", SHIFT, [2, 2, 1, True], None),
    ("ArrowLeft", 0, [0, 2, 1, True], None), ("Enter", 0, [0, 2, 0, True], None), ("Delete", 0, [1, 1, 0, True], None)]

# The state of the strip after a click of the mouse on the plus that follows the key presses.
STATE_AFTER_CLICK = [5, 2, 1, False]

# The text of the heading of the splash screen, where the page shows a problem.
SPLASH_HEADING = "document.querySelector('.splash h2')?.textContent ?? null"

# The scope of the service worker that controls the page, or null.
SERVICE_WORKER_SCOPE = "navigator.serviceWorker.getRegistration().then(registration => registration?.scope ?? null)"

# The icon store module of the page, which the app imports from the same address.
ICON_STORE = "import(new URL('icon-store.js', document.baseURI).href)"
PUT_ICON = (f"{ICON_STORE}.then(store => store.Put({json.dumps(ICON_NAME)}, "
    f"{{ slice: () => new Uint8Array({json.dumps(list(ICON_BYTES))}), dispose: () => {{}} }}))")
GET_ICON = f"{ICON_STORE}.then(store => Promise.all([store.Get({json.dumps(ICON_NAME)}), store.Names()]))"

# The state of the page's start: its isolation, its service worker, its reload count and the files it loaded.
PAGE_STATE = ("JSON.stringify({ isolated: crossOriginIsolated, "
    "controlled: navigator.serviceWorker.controller !== null, "
    f"reloads: sessionStorage.getItem({json.dumps(RELOAD_COUNT_KEY)}), ready: document.readyState, "
    "loaded: performance.getEntriesByType('resource').map(entry => entry.name.split('/').pop()) })")

# The mark set on the page before the reload of the icon case, which the reloaded page no longer holds.
RELOAD_MARK = "browserCheckBeforeReload"

# The error log, or null.
ERROR_LOG = f"localStorage.getItem({json.dumps(ERROR_LOG_KEY)})"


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

# Run before every document of the reload-limit case: sets the reload count to the limit.
SET_RELOAD_COUNT = f"sessionStorage.setItem({json.dumps(RELOAD_COUNT_KEY)}, {json.dumps(str(RELOAD_LIMIT))});"


class DevToolsError(Exception):
    pass


# A web server on 127.0.0.1 that serves the publication under the subpath and answers 404 for every other path and
# for the file names it refuses. Keeps the path of every request.
class PublicationServer:
    def __init__(self, refused):
        self.paths = []
        handler = functools.partial(self._handler_type(refused), directory=PUBLICATION)
        self._server = http.server.ThreadingHTTPServer((HOST, 0), handler)
        threading.Thread(target=self._server.serve_forever, daemon=True).start()
        self.address = f"http://{HOST}:{self._server.server_address[1]}{SUBPATH}"

    def _handler_type(self, refused):
        paths = self.paths

        class Handler(http.server.SimpleHTTPRequestHandler):
            # Keeps the request's path and maps it into the publication before the handler of GET and HEAD reads
            # the file. Answers 404 when the path lies outside the subpath or names a refused file.
            def send_head(self):
                paths.append(self.path)
                path = self.path.split("?", 1)[0]

                if not path.startswith(SUBPATH) or os.path.basename(path) in refused:
                    self.send_error(404)
                    return None

                self.path = "/" + self.path[len(SUBPATH):]
                return super().send_head()

            def log_message(self, message_format, *arguments):
                pass

        return Handler

    def stop(self):
        self._server.shutdown()


# A file descriptor that the pipe end moves to, at FIRST_PIPE_DESCRIPTOR or above and closed on exec.
def moved_up(descriptor):
    moved = fcntl.fcntl(descriptor, fcntl.F_DUPFD, FIRST_PIPE_DESCRIPTOR)
    os.set_inheritable(moved, False)
    os.close(descriptor)
    return moved


# Headless Chromium on a DevTools pipe, with every event it sent kept in events.
class Chromium:
    def __init__(self):
        to_chromium_read, to_chromium = (moved_up(end) for end in os.pipe())
        from_chromium, from_chromium_write = (moved_up(end) for end in os.pipe())
        self._log = open(CHROMIUM_LOG, "w")
        self._process = subprocess.Popen(
            ["bash", "-c", 'exec "${@:3}" 3<&"$1" 4>&"$2"', "bash", str(to_chromium_read), str(from_chromium_write),
                "chromium", "--headless", "--no-sandbox", "--enable-logging=stderr", "--remote-debugging-pipe"],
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
    # reply comes in COMMAND_SECONDS and with EOFError when Chromium is gone.
    def send(self, method, params=None, session=None):
        self._last_command += 1
        command = {"id": self._last_command, "method": method, "params": params or {}}

        if session:
            command["sessionId"] = session

        os.write(self._to_chromium, json.dumps(command).encode() + b"\0")
        deadline = time.monotonic() + COMMAND_SECONDS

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
                raise EOFError("Chromium closed its pipe")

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

        self.send("Emulation.setDeviceMetricsOverride",
            {"width": PAGE_WIDTH, "height": PAGE_HEIGHT, "deviceScaleFactor": 1, "mobile": False})

        if script:
            self.send("Page.addScriptToEvaluateOnNewDocument", {"source": script})

    def send(self, method, params=None):
        return self._chromium.send(method, params, self.session)

    def open(self, address):
        self.send("Page.navigate", {"url": address})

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
            self.send("Input.dispatchMouseEvent",
                {"type": kind, "x": x, "y": y, "button": "left", "buttons": buttons, "clickCount": 1})
            time.sleep(CLICK_SECONDS)

    # Presses and releases the key of KEYS with the modifier flags.
    def press_key(self, key, modifiers):
        code, text = KEYS[key]
        event = {"key": key, "code": key, "windowsVirtualKeyCode": code, "modifiers": modifiers}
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

    # The text of each console warning of the page.
    def warnings(self):
        return [" ".join(str(argument.get("value")) for argument in call["args"])
            for call in self._chromium.events_of("Runtime.consoleAPICalled", self.session) if call["type"] == "warning"]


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
ERROR_LOG_CHECK = "Error log entry from a reported error"
ICONS_CHECK = "Icons survive a reload"
KEYBOARD_CHECK = "Tab strip by keyboard"


# The start case: starts the app under the subpath and checks the isolation and the service worker's scope, then the
# error log and the icon store once the app runs.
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
        for name in (ERROR_LOG_CHECK, ICONS_CHECK, KEYBOARD_CHECK):
            results.check(name, False, "not run, because the app did not start")

        return page

    page.save_screenshot("Started")
    controls = accessible_controls(page)
    results.check("Accessible tab strip", controls[:len(STRIP_CONTROLS)] == STRIP_CONTROLS,
        f"the accessibility tree holds {controls}")
    check_error_log(page, results)
    check_icons(page, server, results)
    check_keyboard(page, results)
    return page


# The controls with a role of CONTROL_ROLES in Chromium's accessibility tree of the page, depth first, as STRIP_CONTROLS
# gives them.
def accessible_controls(page):
    nodes = {node["nodeId"]: node for node in page.send("Accessibility.getFullAXTree")["nodes"]}

    def walk(node, parent_role):
        role = None if node["ignored"] else node["role"]["value"]

        if role in CONTROL_ROLES:
            selected = any(state["name"] == "selected" and state["value"]["value"] for state in node["properties"])
            yield role, node["name"]["value"], selected, parent_role == "tablist"

        for child in node.get("childIds", []):
            if child in nodes:
                yield from walk(nodes[child], role if role in CONTROL_ROLES else parent_role)

    return [control for node in nodes.values() if "parentId" not in node for control in walk(node, None)]


# Puts an icon into the icon store, reloads the page from its script and reads the icon back once the app runs again.
# When it does not run again, prints the state of the page and the requests that reached the server after the reload.
def check_icons(page, server, results):
    page.value(PUT_ICON)
    page.value(f"globalThis.{RELOAD_MARK} = true")
    requested = len(server.paths)
    page.value("setTimeout(() => location.reload())")
    restarted = page.waits_for(f"globalThis.{RELOAD_MARK} === undefined && {STARTED}", True, START_SECONDS)

    if not restarted:
        results.check(ICONS_CHECK, False, f"the app did not start again after the reload, with the page "
            f"{page.value(PAGE_STATE)} and the requests {server.paths[requested:]}")
        return

    stored, names = page.value(GET_ICON)
    results.check(ICONS_CHECK, stored == ICON_DATA_URL and ICON_NAME in names.split("\n"),
        f"after the reload the store gives {stored} for {ICON_NAME}, and the names {names.split()}")


# Prints what the strip does today with clicks that no press of the mouse starts, where the focus goes after a click of
# the mouse on a tab while a text box has it, and saves a screenshot of the strip after each control was told to focus.
def probe_strip(page, results):
    tab = "document.querySelector('[role=\"tab\"]')"
    count = "document.querySelectorAll('[role=\"tab\"]').length"
    plus = "document.querySelector('[role=\"tablist\"] [data-role=\"StripButton\"]')"
    dispatch = ("(control => { const box = control.getBoundingClientRect(); const place = { bubbles: true, "
        "clientX: box.x + box.width / 2, clientY: box.y + box.height / 2, button: 0 }; "
        "for (const [type, detail] of [['mousedown', 0], ['mouseup', 0], ['click', 1]]) "
        "{ control.dispatchEvent(new MouseEvent(type, { ...place, detail })); } })")

    for name, control in (("tab", tab), ("close-button", "document.querySelector('[role=\"tab\"] + button')"),
            ("plus", plus)):
        page.value(f"document.activeElement.blur(); {control}.focus()")
        page.save_screenshot(f"Before-focused-{name}")
        print(f"Probe: {name} takes the focus: {page.value(f'document.activeElement === {control}')}")

    before = page.value(count)
    page.value(f"{plus}.click()")
    time.sleep(3)
    print(f"Probe: tabs before and after click() on the plus: {before}, {page.value(count)}")
    page.value(f"{dispatch}({plus})")
    time.sleep(3)
    print(f"Probe: tabs after the events of assistive technology in Chromium on the plus: {page.value(count)}")
    print(f"Probe: error log: {page.value(ERROR_LOG)!r}")
    page.value("document.body.append(Object.assign(document.createElement('input'), { id: 'probe' })); "
        "document.querySelector('#probe').focus()")
    print(f"Probe: focus before the click on the tab: {page.value('document.activeElement.id')!r}")
    page.click_element(tab, MESSAGE_SECONDS)
    print(f"Probe: focus after the click on the tab: {page.value('document.activeElement.outerHTML.slice(0, 80)')!r}")


# Makes the key presses of KEY_PRESSES on the reloaded page and then clicks the plus with the mouse. Fails at the first
# one that does not bring the strip into its state.
def check_keyboard(page, results):
    page.send("Emulation.setFocusEmulationEnabled", {"enabled": True})
    probe_strip(page, results)
    page.value("document.querySelector('#probe').remove()")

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


# Opens the language list, saves a screenshot of it, chooses its second language, whose settings write the browser
# refuses, and waits for the error log to hold the refused write's error. Fails when the language button or the row
# does not show.
def check_error_log(page, results):
    if not page.click_element(LANGUAGE_BUTTON, MESSAGE_SECONDS):
        results.check(ERROR_LOG_CHECK, False, "the page does not show the language button")
        page.save_screenshot("Error-log")
        return

    if not page.waits_for(f"{middle_of(SECOND_LANGUAGE)} !== null", True, MESSAGE_SECONDS):
        results.check(ERROR_LOG_CHECK, False, "the page does not show the second row of the language list")
        page.save_screenshot("Error-log")
        return

    page.save_screenshot("Language-list")
    page.click_element(SECOND_LANGUAGE, MESSAGE_SECONDS)

    logged = page.waits_for(f"{ERROR_LOG}?.includes({json.dumps(REFUSED_WRITE)}) ?? false", True, MESSAGE_SECONDS)
    results.check(ERROR_LOG_CHECK, logged,
        f"the error log holds {json.dumps(page.value(ERROR_LOG))}")

    if not logged:
        page.save_screenshot("Error-log")


# Opens the page at the address with the script run before every document, and checks that its splash heading and a
# console warning show the message, or a text that starts with it when whole is False. Returns the page, whether both
# show it and what they show.
def check_message(chromium, address, script, message, whole):
    page = Page(chromium, script)
    page.open(address)
    heading = f"({SPLASH_HEADING})?.trim()"
    shows = f"{heading} === {json.dumps(message)}" if whole else f"{heading}.startsWith({json.dumps(message)}) ?? false"
    shown = page.waits_for(shows, True, MESSAGE_SECONDS)
    warnings = page.warnings()
    warned = any(text == message if whole else text.startswith(message) for text in warnings)
    return page, shown and warned, \
        f"the splash heading reads {json.dumps(page.value(heading))}, and the console warnings are {warnings}"


# Checks that every request that reached a server or left a page lies under the subpath of its server.
def check_requests(chromium, servers, results):
    outside = [path for server in servers for path in server.paths if not path.startswith(SUBPATH)]
    addresses = tuple(server.address for server in servers)
    outside += [url for url in (event["request"]["url"] for event in chromium.events_of("Network.requestWillBeSent"))
        if not url.startswith(addresses + ("data:", "blob:"))]
    count = sum(len(server.paths) for server in servers)
    results.check("Every request under the subpath", not outside,
        f"{count} requests reached the servers, and these lie outside the subpath: {outside}")


# Checks that no page threw an uncaught error and that Chromium's log reports none.
def check_uncaught(chromium, results):
    thrown = [event["exceptionDetails"].get("exception", {}).get("description") or event["exceptionDetails"]["text"]
        for event in chromium.events_of("Runtime.exceptionThrown")]

    with open(CHROMIUM_LOG, encoding="utf-8", errors="replace") as log:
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
    servers = [PublicationServer(set()), PublicationServer({SERVICE_WORKER})]
    chromium = Chromium()
    results = Results()

    def reload_limit():
        page, shown, found = check_message(chromium, servers[0].address, SET_RELOAD_COUNT, RELOAD_LIMIT_MESSAGE, True)
        results.check("Reload-limit message", shown, found)
        return page

    def failed_registration():
        page, shown, found = check_message(chromium, servers[1].address, None, FAILED_REGISTRATION_MESSAGE, False)
        results.check("Failed-registration message", shown, found)
        return page

    try:
        run_case("Start case", lambda: check_start(chromium, servers[0], results), results)
        run_case("Reload-limit case", reload_limit, results)
        run_case("Failed-registration case", failed_registration, results)
        check_requests(chromium, servers, results)
    finally:
        chromium.stop()

        for server in servers:
            server.stop()

    check_uncaught(chromium, results)

    if results.failed:
        print(f"::error::{len(results.failed)} failed checks of the browser app under a subpath: "
            f"{', '.join(results.failed)}")
        print("Chromium's log:")

        with open(CHROMIUM_LOG, encoding="utf-8", errors="replace") as log:
            print(log.read())

        sys.exit(1)

    print("The browser app ran under a subpath and passed every check.")


main()
