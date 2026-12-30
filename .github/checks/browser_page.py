# The control of a page in the Chromium of browser_chromium.py: its size, what it holds and the waits for it. A wait
# that does not come about fails with StepFailure, which names the step and what the page held.
from browser_devtools_error import DevToolsError
from driver.clock import Clock
from driver.step_failure import StepFailure
from driver.synchronizer import wait_until

# The seconds to wait for the page to show a state.
STATE_SECONDS = 20

# The size of a new page in CSS pixels.
PAGE_WIDTH = 1280
PAGE_HEIGHT = 800

# The address of a page that is not the app.
EMPTY_PAGE = "about:blank"

# Lets performance.getEntriesByType('resource') list each file that a document loads. By default the list holds 250, and
# the browser leaves out every later one. The number is the largest that the browser takes.
LIST_EVERY_FILE = "performance.setResourceTimingBufferSize(0xFFFFFFFF)"

# Ends once Chromium has drawn what the page shows now.
NEXT_DRAWN = "new Promise(done => requestAnimationFrame(() => requestAnimationFrame(() => done(true))))"


# The expression on one line, for a message.
def on_one_line(expression):
    return " ".join(expression.split())


# A page in a browser context of its own.
class Page:
    # Makes the page in the size of PAGE_WIDTH by PAGE_HEIGHT. Runs LIST_EVERY_FILE before every document, and then the
    # script when one is given.
    def __init__(self, chromium, script=None):
        self._chromium = chromium
        self._clock = Clock()
        self._context = chromium.send("Target.createBrowserContext")["browserContextId"]
        target = chromium.send("Target.createTarget", {"url": EMPTY_PAGE, "browserContextId": self._context})
        attached = chromium.send("Target.attachToTarget", {"targetId": target["targetId"], "flatten": True})
        self._session = attached["sessionId"]

        for method in ("Runtime.enable", "Network.enable", "Page.enable"):
            self.send(method)

        self.set_size()

        for source in filter(None, (LIST_EVERY_FILE, script)):
            self.send("Page.addScriptToEvaluateOnNewDocument", {"source": source})

    # Closes the page and its browser context, which gives back their memory.
    def close(self):
        self._chromium.send("Target.disposeBrowserContext", {"browserContextId": self._context})

    # Sends one command to the page as Chromium.send does.
    def send(self, method, params=None):
        return self._chromium.send(method, params, self._session)

    # Loads the page at the address.
    def open(self, address):
        self.send("Page.navigate", {"url": address})

    # Gives the page its size and waits until its parts have their places.
    def set_size(self):
        self.send("Emulation.setDeviceMetricsOverride",
            {"width": PAGE_WIDTH, "height": PAGE_HEIGHT, "deviceScaleFactor": 1, "mobile": False})
        self.wait_for("[innerWidth, innerHeight]", [PAGE_WIDTH, PAGE_HEIGHT])
        self.wait_for(NEXT_DRAWN, True)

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

    # Whether the expression gives the value within the seconds, for a caller that reports the answer.
    def waits_for(self, expression, value, seconds=STATE_SECONDS):
        try:
            self.wait_for(expression, value, seconds)
        except StepFailure:
            return False

        return True

    # Waits until the expression gives the value. Counts a look that fails, such as one during a reload, as a miss.
    # Fails the step with what the last look found when the seconds are over.
    def wait_for(self, expression, value, seconds=STATE_SECONDS):
        step = f"wait for {on_one_line(expression)}"
        expected = repr(value)

        # The value of the expression now. Fails the step with the error that the expression throws.
        def look():
            try:
                return self.value(expression)
            except DevToolsError as error:
                raise StepFailure(step, expected, str(error)) from error

        wait_until(self._clock, step, expected, look, lambda found: found == value, seconds)
