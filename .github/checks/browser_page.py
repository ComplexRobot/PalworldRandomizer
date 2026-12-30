# The control of a page in the Chromium of browser_chromium.py: its size, its mouse, finger and keyboard, what it holds
# and the waits for it. A step that does not come about fails with StepFailure, which names the step and what the page
# held.
import base64
import contextlib
import itertools
import os

from browser_chromium import TEMP
from browser_devtools_error import DevToolsError
from driver.clock import Clock
from driver.rectangle import Rectangle
from driver.step_failure import StepFailure
from driver.synchronizer import wait_until

SCREENSHOTS = os.path.join(TEMP, "browser-screenshots")

# The seconds to wait for the page to show a state.
STATE_SECONDS = 20

# The size of a new page in CSS pixels.
PAGE_WIDTH = 1280
PAGE_HEIGHT = 800

# The address of a page that is not the app.
EMPTY_PAGE = "about:blank"

# How many pixels of its screen a phone draws for one CSS pixel, across and down.
PHONE_SCALE = 2

# The flag of the operation with which another program lets a page take its files.
COPY_OPERATION = 1

# The buttons of the mouse, each with its name and its flag among the buttons that are down.
LEFT_BUTTON = ("left", 1)

# Lets performance.getEntriesByType('resource') list each file that a document loads. By default the list holds 250, and
# the browser leaves out every later one. The number is the largest that the browser takes.
LIST_EVERY_FILE = "performance.setResourceTimingBufferSize(0xFFFFFFFF)"

# Ends once Chromium has drawn what the page shows now. Until then a press on a new menu also reaches a scrollbar below
# it, faster than any user can press.
NEXT_DRAWN = "new Promise(done => requestAnimationFrame(() => requestAnimationFrame(() => done(true))))"

# The left, the top, the width and the height of the element, or null for none or one without a size.
AREA = """(element => {
    const { left, top, width, height } = element?.getBoundingClientRect() ?? { width: 0 };
    return width > 0 && height > 0 ? [left, top, width, height] : null;
})"""

# The area of the element as AREA gives it, or null as well while a click on its middle would hit another element.
AREA_IN_REACH = f"""(element => {{
    const area = {AREA}(element);
    const [left, top, width, height] = area ?? [];
    return area !== null && element.contains(document.elementFromPoint(left + width / 2, top + height / 2))
        ? area : null;
}})"""


# The expression on one line, for a message.
def on_one_line(expression):
    return " ".join(expression.split())


# Whether the event of Chromium says that a page wrote the text to the console.
def is_message(event, text):
    return (event.get("method") == "Runtime.consoleAPICalled"
        and [argument.get("value") for argument in event["params"]["args"]] == [text])


# A page in a browser context of its own.
class Page:
    # Makes the page in the size of PAGE_WIDTH by PAGE_HEIGHT. Runs LIST_EVERY_FILE before every document, and then the
    # script when one is given.
    def __init__(self, chromium, script=None):
        self._chromium = chromium
        self._clock = Clock()
        self.address = EMPTY_PAGE
        self._is_phone = False
        self._context = chromium.send("Target.createBrowserContext")["browserContextId"]
        target = chromium.send("Target.createTarget", {"url": self.address, "browserContextId": self._context})
        attached = chromium.send("Target.attachToTarget", {"targetId": target["targetId"], "flatten": True})
        self._session = attached["sessionId"]

        for method in ("Runtime.enable", "Network.enable", "Page.enable"):
            self.send(method)

        self.set_size()

        for source in filter(None, (LIST_EVERY_FILE, script)):
            self.send("Page.addScriptToEvaluateOnNewDocument", {"source": source})

    # Closes the page and its browser context, which gives back their memory. Its events stay with Chromium.
    def close(self):
        self._chromium.send("Target.disposeBrowserContext", {"browserContextId": self._context})

    # Sends one command to the page as Chromium.send does.
    def send(self, method, params=None):
        return self._chromium.send(method, params, self._session)

    # Loads the page at the path below the address of the app.
    def open(self, address, path=""):
        self.address = address
        self.send("Page.navigate", {"url": address + path})

    # Gives the page the size in CSS pixels and waits until its parts have their places.
    def set_size(self, width=PAGE_WIDTH, height=PAGE_HEIGHT):
        self._set_screen(width, height, 1, False)

    # Gives the page the size in CSS pixels, the mobile mode and, from now on, the touch screen of a phone.
    def become_phone(self, width, height):
        self._is_phone = True
        self.send("Emulation.setTouchEmulationEnabled", {"enabled": True})
        self._set_screen(width, height, PHONE_SCALE, True)

    # Gives the page the size in CSS pixels, each drawn with as many pixels of the screen as the scale tells across and
    # down, and the mobile mode or none, and waits until its parts have their places.
    def _set_screen(self, width, height, scale, is_mobile):
        self.send("Emulation.setDeviceMetricsOverride",
            {"width": width, "height": height, "deviceScaleFactor": scale, "mobile": is_mobile})
        self.wait_for("[innerWidth, innerHeight]", [width, height])
        self._wait_for_places()

    # Waits until the app has fitted the page to a change of the window, the text or the colors. The app measures its
    # areas only as the browser draws the next picture, so until then a control can stand where a click misses it.
    def _wait_for_places(self):
        self.wait_for(NEXT_DRAWN, True)

    # Makes the page act as on a touch screen inside the with block, which a phone does all the time.
    @contextlib.contextmanager
    def touch_screen(self):
        self.send("Emulation.setTouchEmulationEnabled", {"enabled": True})

        try:
            yield
        finally:
            self.send("Emulation.setTouchEmulationEnabled", {"enabled": self._is_phone})

    # The value of the expression in the page, awaited when it is a promise. Fails with DevToolsError when it throws.
    def value(self, expression):
        result = self.send("Runtime.evaluate", {"expression": expression, "returnByValue": True, "awaitPromise": True})

        if "exceptionDetails" in result:
            raise DevToolsError(f"{expression}: {result['exceptionDetails'].get('exception', {}).get('description')}")

        return result["result"].get("value")

    # The value of the expression as a text for a message, or the text of the error that it throws.
    def described(self, expression):
        try:
            return str(self.value(expression))
        except DevToolsError as error:
            return str(error)

    # Whether the expression gives the value within the seconds, for a check that reports the answer.
    def waits_for(self, expression, value, seconds=STATE_SECONDS):
        try:
            self.wait_for(expression, value, seconds)
        except StepFailure:
            return False

        return True

    # Waits until the expression gives the value, and fails the step when it does not within the seconds.
    def wait_for(self, expression, value, seconds=STATE_SECONDS):
        self._wait_until(f"wait for {on_one_line(expression)}", repr(value), expression, lambda found: found == value,
            seconds)

    # The area of the element that the expression gives, once it shows. Fails the step when it does not in time.
    def area_of(self, element):
        return Rectangle(*self._wait_until(f"find {on_one_line(element)}", "an element that shows",
            f"{AREA}({element})", lambda area: area is not None, STATE_SECONDS))

    # The value of the expression once accepts takes it. Counts a look that fails, such as one during a reload, as a
    # miss. Fails the step with what the last look found when the seconds are over.
    def _wait_until(self, step, expected, expression, accepts, seconds):
        # The value of the expression now. Fails the step with the error that the expression throws.
        def look():
            try:
                return self.value(expression)
            except DevToolsError as error:
                raise StepFailure(step, expected, str(error)) from error

        return wait_until(self._clock, step, expected, look, accepts, seconds)

    # The middle of the element that the expression gives, once it shows and a press there would hit it. Fails the step
    # when it does not in time.
    def _middle_in_reach(self, element):
        return Rectangle(*self._wait_until(f"press {on_one_line(element)}", "an element that shows and takes the press",
            f"{AREA_IN_REACH}({element})", lambda found: found is not None, STATE_SECONDS)).center

    # Clicks the middle of the element that the expression gives, once the click would hit it.
    def click_element(self, element, button=LEFT_BUTTON):
        self.click(self._middle_in_reach(element), button)

    # Taps the middle of the element that the expression gives with a finger, once the finger would hit it.
    def tap_element(self, element):
        self.tap(self._middle_in_reach(element))

    # Clicks the button at the point.
    def click(self, point, button=LEFT_BUTTON):
        self.press(point, button)
        self.release(point, button)

    # Moves the mouse to the point and presses the button there.
    def press(self, point, button=LEFT_BUTTON):
        name, flag = button
        self._send_mouse("mouseMoved", point, name, 0, 1)
        self._send_mouse("mousePressed", point, name, flag, 1)

    # Releases the button at the point.
    def release(self, point, button=LEFT_BUTTON):
        name, _ = button
        self._send_mouse("mouseReleased", point, name, 0, 1)

    # Drags the files to the point and drops them there, as from a window of another program.
    def drop_files(self, point, *files):
        self.drag_files(("dragEnter", "dragOver", "drop"), point, *files)

    # Sends the events of a drag with the files at the point, each by the name of its kind in DevTools.
    def drag_files(self, kinds, point, *files):
        data = {"items": [], "files": [str(file) for file in files], "dragOperationsMask": COPY_OPERATION}

        for kind in kinds:
            self.send("Input.dispatchDragEvent", {"type": kind, "x": point.left, "y": point.top, "data": data})

    # Has the browser hand each file dialog of the page to choose_file from now on. It shows none, and closes one whose
    # files it could remember without a file.
    def catch_file_dialogs(self):
        self.send("Page.setInterceptFileChooserDialog", {"enabled": True})

    # Chooses the file in the newest ordinary file dialog that the page opened.
    def choose_file(self, file):
        dialog = self._chromium.events_of("Page.fileChooserOpened", self._session)[-1]
        self.send("DOM.setFileInputFiles", {"files": [str(file)], "backendNodeId": dialog["backendNodeId"]})

    # Taps the point with a finger.
    def tap(self, point):
        with self.touch_screen():
            self.put_finger(point)
            self._send_touch("touchEnd")

    # Puts a finger on the point of a touch screen.
    def put_finger(self, point):
        self._send_touch("touchStart", point)

    # Sends the event of a touch screen with the finger at each of the points, none once it lifts.
    def _send_touch(self, kind, *points):
        self.send("Input.dispatchTouchEvent",
            {"type": kind, "touchPoints": [{"x": point.left, "y": point.top} for point in points]})

    # Sends the event of the mouse at the point with the flags of the buttons that are down.
    def _send_mouse(self, kind, point, button, down, clicks):
        self.send("Input.dispatchMouseEvent", {"type": kind, "x": point.left, "y": point.top, "button": button,
            "buttons": down, "clickCount": clicks})

    # Saves a picture of the page to the folder SCREENSHOTS under the name, with hyphens in the place of its spaces.
    def save_screenshot(self, name):
        data = self.send("Page.captureScreenshot", {"format": "png"})["data"]
        os.makedirs(SCREENSHOTS, exist_ok=True)

        with open(os.path.join(SCREENSHOTS, f"{name.replace(' ', '-')}.png"), "wb") as file:
            file.write(base64.b64decode(data))

    # The text of each message of the page in the console with the type, such as warning.
    def messages(self, message_type):
        return [" ".join(str(argument.get("value")) for argument in call["args"])
            for call in self._chromium.events_of("Runtime.consoleAPICalled", self._session)
            if call["type"] == message_type]

    # The address of each request of the page so far.
    def requests(self):
        return [event["request"]["url"]
            for event in self._chromium.events_of("Network.requestWillBeSent", self._session)]

    # The address of each request of the page before it wrote the text to the console.
    def requests_before(self, text):
        events = self._chromium.events(self._session)
        return [event["params"]["request"]["url"]
            for event in itertools.takewhile(lambda event: not is_message(event, text), events)
            if event.get("method") == "Network.requestWillBeSent"]
