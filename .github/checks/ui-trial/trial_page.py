# The trial page in the Photino window or in a browser, driven by real input and judged by what the page reports.
import functools
import http.server
import json
import os
import subprocess
import tempfile
import threading
import time
from pathlib import Path

import systems
from driver.driver_error import DriverError
from driver.key import Key
from driver.mouse_button import MouseButton
from driver.point import Point

HOST = "photino"
START_SECONDS = 90
WAIT_SECONDS = 6


# A step of the trial that did not come out as it should.
class Failed(Exception):
    pass


# Serves the folder and writes each report of the page as a line to the file.
class PageServer(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, ".js": "text/javascript"}

    def __init__(self, report, *arguments, **options):
        self._report = report
        super().__init__(*arguments, **options)

    def do_POST(self):
        text = self.rfile.read(int(self.headers["Content-Length"]))

        with self._report[0].open("ab") as lines:
            lines.write(text + b"\n")

        self.send_response(204)
        self.end_headers()

    def log_message(self, *arguments):
        pass


# The queue holds as many connections as a page opens at once.
class Server(http.server.ThreadingHTTPServer):
    request_queue_size = 128


# One start of the page. The port of the server stays the same, so that a browser keeps the saved layout.
class TrialPage:
    server = None
    report_file = []

    def __init__(self, target, folder, version, query, clock, device, profile=None):
        self.target = target
        self.folder = Path(folder).resolve()
        self.report = Path(tempfile.mkdtemp()) / "report.txt"
        self.report.touch()
        self.device = device
        self.clock = clock
        self.offset = (0, 0)
        self.scale = 1
        self.before = frozenset(process.pid for process in systems.web_kit_processes()) if systems.MAC else frozenset()
        page = f"{version}.html?{query}"
        environment = dict(os.environ)

        if target == HOST:
            environment.update(TRIAL_PAGE=page, TRIAL_FOLDER=str(self.folder), TRIAL_REPORT=str(self.report))
            self.command = [os.environ["TRIAL_WINDOW"]]
        else:
            if TrialPage.server is None:
                handler = functools.partial(PageServer, TrialPage.report_file, directory=str(self.folder))
                TrialPage.server = Server(("127.0.0.1", 0), handler)
                threading.Thread(target=TrialPage.server.serve_forever, daemon=True).start()

            TrialPage.report_file[:] = [self.report]
            address = f"http://127.0.0.1:{TrialPage.server.server_address[1]}/{page}"
            self.command = profile[:-1] + [address] if profile else systems.browser_command(target, address)

        self.started = time.time()
        output = None if target == HOST else subprocess.DEVNULL
        self.process = subprocess.Popen(self.command, env=environment, stdin=subprocess.DEVNULL, stdout=output,
            stderr=output)

    # Waits until the page is usable and finds where it lies on the screen.
    def open(self):
        self.wait("the page to be usable", lambda state: "usable" in state["marks"], START_SECONDS)
        self.clock.sleep(1)
        systems.bring_to_front({process.pid for process in systems.tree_of(self.process.pid)})
        self.clock.sleep(1)
        left, top = systems.screen_center()
        self.device.move_pointer(Point(left - 20, top - 20))
        self.clock.sleep(0.3)

        for step in range(20):
            if step % 5 == 4:
                systems.bring_to_front({process.pid for process in systems.tree_of(self.process.pid)})

            self.device.move_pointer(Point(left + step % 2, top))
            self.clock.sleep(0.2)
            state = self.state()

            if state["pointer"]:
                break

        state = self.wait("the pointer in the page", lambda state: state["pointer"] != [])
        self.clock.sleep(0.4)
        self.device.move_pointer(Point(left, top))
        self.clock.sleep(0.5)
        state = self.state()
        self.scale = 1 if systems.MAC else state["ratio"]
        self.offset = (left - state["pointer"][0] * self.scale, top - state["pointer"][1] * self.scale)
        return state

    # The last state that the page reported.
    def state(self):
        for line in reversed(self.report.read_bytes().split(b"\n")[:-1]):
            state = json.loads(line)

            if state["kind"] == "state":
                return state

        raise Failed("the page reported nothing")

    # Waits until accept takes the state, and returns it.
    def wait(self, what, accept, seconds=WAIT_SECONDS):
        end = time.monotonic() + seconds
        state = None

        while time.monotonic() < end:
            if self.process.poll() not in (None, 0):
                raise Failed(f"the app ended with {self.process.returncode} while waiting for {what}")

            try:
                state = self.state()

                if accept(state):
                    return state
            except Failed:
                pass

            time.sleep(0.05)

        raise Failed(f"no {what} within {seconds} s")

    # The point of the screen for the place in the page.
    def point(self, left, top):
        return Point(self.offset[0] + left * self.scale, self.offset[1] + top * self.scale)

    # Clicks in the middle of the place.
    def click(self, place):
        self.device.move_pointer(self.point(place[0] + place[2] / 2, place[1] + place[3] / 2))
        self.clock.sleep(0.15)
        self.device.click(MouseButton.LEFT, 1)
        self.clock.sleep(0.3)

    # Clicks the control with the name.
    def click_control(self, name):
        self.click(self.wait(f"control {name}", lambda state: state["controls"].get(name, {}).get("place"))
            ["controls"][name]["place"])

    # Drags from one point of the page to another in small steps, and calls middle before the release.
    # The page may lock the pointer in the meantime, which then does not follow the driver.
    def drag(self, start, end, middle=None, steps=24, locks=False):
        self.device.move_pointer(self.point(*start))
        self.clock.sleep(0.2)
        self.device.press_button(MouseButton.LEFT)
        self.clock.sleep(0.15)

        try:
            for step in range(1, steps + 1):
                try:
                    self.device.move_pointer(self.point(start[0] + (end[0] - start[0]) * step / steps,
                        start[1] + (end[1] - start[1]) * step / steps))
                except DriverError:
                    if not locks:
                        raise

                self.clock.sleep(0.03)

            if locks:
                return

            self.clock.sleep(0.3)
            self.device.move_pointer(self.point(end[0], end[1] + 1))
            self.clock.sleep(0.3)

            if middle is not None:
                middle()
        finally:
            self.device.release_button(MouseButton.LEFT)

        self.clock.sleep(0.7)

    # Presses the keys together.
    def press(self, *keys):
        for key in keys:
            self.device.press_key(key)

        for key in reversed(keys):
            self.device.release_key(key)

        self.clock.sleep(0.15)

    # Types the text.
    def type(self, text, pause=0.05):
        for character in text:
            self.device.type_text(character)
            self.clock.sleep(pause)

    # Starts the count of the frames again.
    def reset_frames(self):
        self.press(Key.F8)
        self.clock.sleep(0.2)

    # The memory of the app in megabytes.
    def memory(self):
        return systems.memory_of(systems.tree_of(self.process.pid, self.before))

    # Ends the app with every process below it.
    def close(self):
        processes = systems.tree_of(self.process.pid, self.before)

        if self.target == "safari":
            subprocess.run(["osascript", "-e", 'quit app "Safari"'], check=False)

        systems.ask_to_close({process.pid for process in processes})

        try:
            self.process.wait(4 if systems.WINDOWS else 0.1)
        except subprocess.TimeoutExpired:
            pass

        for process in processes[:1] if not systems.WINDOWS else processes:
            try:
                process.terminate()
            except Exception:
                continue

        try:
            self.process.wait(10)
        except subprocess.TimeoutExpired:
            self.process.kill()

        self.clock.sleep(1)
