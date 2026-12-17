# Trial only, never landed. Repeats the live case that failed under xfwm4 in this process, then records for each round
# when the X server reports the middle button up after its release. A RECORD trace lists, in the order the X server
# handled them, the driver's XTEST requests, the queries of the test's own connection, the pointer and keyboard grab
# requests of every client, among them the window manager's AllowEvents, and the device events. The rounds run on the
# app window, on a window of the test that no window manager manages and on the app window with the release sent only
# after the trace shows the window manager's AllowEvents.
import os
import sys
import threading
import time
import unittest
from collections.abc import Callable
from pathlib import Path

from Xlib import X
from Xlib.display import Display
from Xlib.ext import record

from driver.key import Key
from driver.mouse_button import MouseButton
from driver.point import Point
from driver.role import Role
from driver.session import Session
from linux.app_windows import AppWindows
from linux_live_driver import InputTests, LiveTest

CASE = "test_a_pressed_key_and_middle_button_stay_down_until_released"
ROUNDS = 50
POLL_LIMIT_SECONDS = 3.0
POLL_SECONDS = 0.001
ALLOW_LIMIT_SECONDS = 3.0
CONTROL_AREA = (1160, 700, 100, 80)
FIRST_CORE_REQUEST = 26
LAST_CORE_REQUEST = 38
QUERY_POINTER = 38
ALLOW_EVENTS = 35
FAKE_INPUT = 2
TOKEN_LIMIT = 40
CORE_NAMES = {26: "GrabPointer", 27: "UngrabPointer", 28: "GrabButton", 29: "UngrabButton", 30: "ChangeGrab",
    31: "GrabKeyboard", 32: "UngrabKeyboard", 33: "GrabKey", 34: "UngrabKey", 35: "AllowEvents", 36: "GrabServer",
    37: "UngrabServer", 38: "QueryPointer"}
ALLOW_MODES = {0: "AsyncPointer", 1: "SyncPointer", 2: "ReplayPointer", 3: "AsyncKeyboard", 4: "SyncKeyboard",
    5: "ReplayKeyboard", 6: "AsyncBoth", 7: "SyncBoth"}
INPUT_NAMES = {2: "KeyDown", 3: "KeyUp", 4: "ButtonDown", 5: "ButtonUp", 6: "Motion"}
PRESS = "ButtonDown2"
RELEASE = "ButtonUp2"
SESSION_PROGRAMS = ("Xvfb", "Xwayland", "xfwm4", "mutter")
LOG_WORDS = ("EI", "libei", "ei_", "oeffis", "portal", "XTEST", "xtest", "Xwayland")


# Prints one line of the trial's evidence to the stream of the test runner.
def report(text: str) -> None:
    print(f"TRIAL {text}", file=sys.stderr, flush=True)


# The 50 runs of the unmodified case, then the probes.
def load_tests(loader: unittest.TestLoader, standard_tests: unittest.TestSuite,
    pattern: str | None) -> unittest.TestSuite:
    suite = unittest.TestSuite(InputTests(CASE) for _ in range(ROUNDS))
    suite.addTests(loader.loadTestsFromTestCase(ProbeTests))
    return suite


# A RECORD context on two connections of its own that keeps every recorded protocol element with the server time
# and the resource id base of the client it came from.
class Trace:
    # Starts recording. Leaves available false and names why when the X server has no RECORD or it fails.
    def __init__(self, xtest_major: int) -> None:
        self.elements: list[tuple[int, int, int, bytes]] = []
        self.error = ""
        self.available = False
        self._closed = False
        self._control = Display()
        self._data = Display()

        if not self._data.has_extension("RECORD"):
            self.error = "the X server has no RECORD extension"
            return

        self._started = threading.Event()
        self._context = self._data.record_create_context(record.FromServerTime | record.FromClientTime,
            [record.AllClients], [{
                "core_requests": (FIRST_CORE_REQUEST, LAST_CORE_REQUEST),
                "core_replies": (0, 0),
                "ext_requests": (xtest_major, xtest_major, FAKE_INPUT, FAKE_INPUT),
                "ext_replies": (0, 0, 0, 0),
                "delivered_events": (0, 0),
                "device_events": (X.ButtonPress, X.ButtonRelease),
                "errors": (0, 0),
                "client_started": False,
                "client_died": False,
            }])
        self._data.sync()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()
        self.available = self._started.wait(10) and not self.error

    # Stops recording and closes both connections, once.
    def close(self) -> None:
        if self._closed:
            return

        self._closed = True

        if hasattr(self, "_thread"):
            self._control.record_disable_context(self._context)
            self._control.sync()
            self._thread.join(10)

            if not self._thread.is_alive():
                self._data.record_free_context(self._context)
                self._data.sync()

        self._control.close()
        self._data.close()

    # Receives the recorded protocol until recording stops.
    def _run(self) -> None:
        try:
            self._data.record_enable_context(self._context, self._take)
        except Exception as error:
            self.error = f"{type(error).__name__}: {error}"
            self._started.set()

    # Keeps each protocol element of the reply: a request by its length field, a device event as 32 bytes.
    def _take(self, reply: object) -> None:
        category = getattr(reply, "category")

        if category == record.StartOfData:
            self._started.set()
            return

        if category not in (record.FromServer, record.FromClient):
            return

        data = bytes(getattr(reply, "data"))
        base = getattr(reply, "id_base")
        position = 0

        while position + 8 <= len(data):
            stamp = int.from_bytes(data[position:position + 4], "little")
            start = position + 4
            size = int.from_bytes(data[start + 2:start + 4], "little") * 4 if category == record.FromClient else 32

            if size == 0:
                break

            self.elements.append((category, base, stamp, data[start:start + size]))
            position = start + size


# The rounds of the probe, each in its own session with a new app, and what the trace shows of them.
class ProbeTests(LiveTest):
    clients: dict[int, str]
    id_mask: int
    xtest_major: int
    window_manager_allows = False

    # Names the clients of the trace and prints the facts of the session's input path.
    @classmethod
    def setUpClass(cls) -> None:
        super().setUpClass()
        info = cls.state.display.info
        cls.id_mask = info.resource_id_mask
        cls.xtest_major = cls.state.query_extension("XTEST").major_opcode
        check = cls.server.values("_NET_SUPPORTING_WM_CHECK")[0]
        cls.clients = {getattr(cls.server, "_display").display.info.resource_id_base: "driver",
            info.resource_id_base: "test", check & ~cls.id_mask: "wm"}
        named = [(f"{base:#x}", name) for base, name in cls.clients.items()]
        report(f"session: window manager {cls.server.text('_NET_WM_NAME', check)!r} check window {check:#x}, "
            f"vendor {info.vendor!r} release {info.release_number}, XWAYLAND extension "
            f"{cls.state.has_extension('XWAYLAND')}, RECORD extension {cls.state.has_extension('RECORD')}, "
            f"XTEST major opcode {cls.xtest_major}, clients {named}")
        report_programs()
        report_session_logs()

    # Rounds on the app window as the failing case runs them.
    def test_b_app_window(self) -> None:
        trace = self.trace()
        rounds = self.run_rounds("app", lambda session: self.search_box(session), False, trace)
        ProbeTests.window_manager_allows = self.summarize("app", rounds, trace)

    # Rounds on an override-redirect window of the test, which no window manager manages or grabs buttons on, with a
    # new app started for each round as in the other rounds.
    def test_c_window_without_a_window_manager_grab(self) -> None:
        left, top, width, height = CONTROL_AREA
        screen = self.state.screen()
        window = screen.root.create_window(left, top, width, height, 0, screen.root_depth, X.InputOutput,
            X.CopyFromParent, background_pixel=screen.white_pixel, override_redirect=True,
            event_mask=X.ButtonPressMask | X.ButtonReleaseMask)
        window.map()
        self.state.sync()
        self.addCleanup(self.state.sync)
        self.addCleanup(window.destroy)
        report(f"control window {window.id:#x} at {left},{top} size {width}x{height}, viewable "
            f"{window.get_attributes().map_state == X.IsViewable}")
        trace = self.trace()
        middle = Point(left + width // 2, top + height // 2)
        rounds = self.run_rounds("control", lambda session: middle, False, trace, window.id)
        self.summarize("control", rounds, trace)

    # Rounds on the app window that send the release only once the trace shows the window manager's AllowEvents after
    # the press. Skipped when the app rounds showed no AllowEvents of the window manager.
    def test_d_release_after_the_window_manager_allows(self) -> None:
        if not ProbeTests.window_manager_allows:
            report("release-after-allow: skipped, the app rounds showed no AllowEvents of the window manager")
            self.skipTest("no AllowEvents of the window manager")

        trace = self.trace()
        rounds = self.run_rounds("release-after-allow", lambda session: self.search_box(session), True, trace)
        self.summarize("release-after-allow", rounds, trace)

    # A new trace that stops when the test ends.
    def trace(self) -> Trace:
        trace = Trace(self.xtest_major)
        self.addCleanup(trace.close)
        report(f"trace available {trace.available} {trace.error}")
        return trace

    # The middle of the search box.
    def search_box(self, session: Session) -> Point:
        return self.only_control(session, "find the search box", Role.TEXT_BOX).bounds.center

    # Runs the rounds, each with a new app, and returns what each observed. A round that fails is kept as its error.
    def run_rounds(self, phase: str, place: Callable[[Session], Point], wait_for_allow: bool, trace: Trace,
        control: int | None = None) -> list[dict[str, object]]:
        rounds: list[dict[str, object]] = []

        for number in range(1, ROUNDS + 1):
            facts: dict[str, object] = {}

            try:
                with self.session() as session:
                    app_window = AppWindows(self.server).only_window(self.target.app.process_id)
                    self.clients[app_window & ~self.id_mask] = "app"
                    facts = self.round_on(session, place(session), wait_for_allow, trace)
                    child = facts["child"]
                    facts["under_pointer"] = ("control" if child == control else "app" if isinstance(child, int)
                        and child and self.server.is_within(app_window, child) else f"{child:#x}")
            except Exception as error:
                facts["error"] = f"{type(error).__name__}: {error}"

            rounds.append(facts)
            report(f"{phase} round {number}: {facts}")

        return rounds

    # One round: the input of the failing case, then the button mask read until it is 0 or 3 seconds passed.
    def round_on(self, session: Session, place: Point, wait_for_allow: bool, trace: Trace) -> dict[str, object]:
        device = self.target.input_device
        facts: dict[str, object] = {"mask_before": self.pointer()[1]}
        session.actions.move(place)
        child = self.state.screen().root.query_pointer().child
        facts["child"] = child if isinstance(child, int) else child.id
        mark = len(trace.elements)
        device.press_key(Key.CONTROL)
        session.defer(lambda: device.release_key(Key.CONTROL))
        device.press_button(MouseButton.MIDDLE)
        pressed = time.monotonic()
        session.defer(lambda: device.release_button(MouseButton.MIDDLE))
        facts["key_after_press"] = self.key_is_down("Control_L")
        facts["mask_after_press"] = self.pointer()[1]

        if wait_for_allow:
            facts["allow_seen_after_ms"] = self.wait_for_allow(trace, pressed, mark)

        device.release_button(MouseButton.MIDDLE)
        released = time.monotonic()
        device.release_key(Key.CONTROL)
        facts["key_after_release"] = self.key_is_down("Control_L")
        mask = self.pointer()[1]
        facts["mask_after_release"] = mask
        polls = 0

        while mask != 0 and time.monotonic() - released < POLL_LIMIT_SECONDS:
            time.sleep(POLL_SECONDS)
            mask = self.pointer()[1]
            polls += 1

        facts["zero_after_ms"] = round((time.monotonic() - released) * 1000, 1) if mask == 0 else None
        facts["reads_not_zero"] = polls
        facts["press_to_release_ms"] = round((released - pressed) * 1000, 1)
        return facts

    # Waits until the trace holds, after the element at mark, the driver's press of button 2 and an AllowEvents of the
    # window manager after it, and returns the milliseconds since the press, or None after 3 seconds.
    def wait_for_allow(self, trace: Trace, pressed: float, mark: int) -> float | None:
        while time.monotonic() - pressed < ALLOW_LIMIT_SECONDS:
            tokens = [self.token(element) for element in trace.elements[mark:]]
            presses = [index for index, (who, name, _) in enumerate(tokens) if (who, name) == ("driver", PRESS)]

            if presses and any(who == "wm" and name.startswith("AllowEvents") for who, name, _ in
                tokens[presses[-1]:]):
                return round((time.monotonic() - pressed) * 1000, 1)

            time.sleep(POLL_SECONDS)

        return None

    # The client, the name and the server time of a recorded protocol element.
    def token(self, element: tuple[int, int, int, bytes]) -> tuple[str, str, int]:
        category, base, stamp, data = element

        if category == record.FromServer:
            kind = data[0] & 0x7F
            return "device", f"{'Down' if kind == X.ButtonPress else 'Up'}{data[1]}", stamp

        who = self.clients.get(base, f"{base:#x}")

        if data[0] == self.xtest_major:
            return who, f"{INPUT_NAMES.get(data[4], data[4])}{data[5]}", stamp

        name = CORE_NAMES.get(data[0], f"core{data[0]}")

        if data[0] == ALLOW_EVENTS:
            name = f"{name}-{ALLOW_MODES.get(data[1], data[1])}"

        return who, name, stamp

    # Prints for each round the trace from the driver's press of button 2 to the next, and the counts of the phase.
    # Returns whether the trace held any AllowEvents of the window manager.
    def summarize(self, phase: str, rounds: list[dict[str, object]], trace: Trace) -> bool:
        trace.close()
        tokens = [self.token(element) for element in trace.elements
            if not (element[0] == record.FromClient and element[3][0] == QUERY_POINTER
                and self.clients.get(element[1]) != "test")]
        starts = [index for index, (who, name, _) in enumerate(tokens) if (who, name) == ("driver", PRESS)]
        report(f"{phase}: {len(rounds)} rounds, {len(starts)} presses of button 2 in the trace of "
            f"{len(trace.elements)} elements, trace error {trace.error!r}")
        table: dict[tuple[object, object], int] = {}
        allows_seen = False

        for number, start in enumerate(starts):
            end = starts[number + 1] if number + 1 < len(starts) else len(tokens)
            segment = tokens[start:end]
            release = next((index for index, (who, name, _) in enumerate(segment) if (who, name) == ("driver",
                RELEASE)), None)
            allows = [index for index, (who, name, _) in enumerate(segment) if who == "wm"
                and name.startswith("AllowEvents")]
            allows_seen = allows_seen or bool(allows)
            before = None if not allows or release is None else allows[0] < release
            queries = 0 if release is None else sum(1 for who, name, _ in
                segment[release:allows[0] if allows else len(segment)] if (who, name) == ("test", "QueryPointer"))
            facts = rounds[number] if number < len(rounds) else {}
            stuck = facts.get("mask_after_release", None)
            key = (None if stuck is None else stuck != 0, before)
            table[key] = table.get(key, 0) + 1
            shown = " ".join(f"{who}:{name}@{stamp - segment[0][2]}" for who, name, stamp in segment[:TOKEN_LIMIT])
            report(f"{phase} trace {number + 1}: first wm AllowEvents before the release {before}, press to first wm "
                f"AllowEvents {segment[allows[0]][2] - segment[0][2] if allows else None} ms, test QueryPointer "
                f"between the release and that AllowEvents {queries}: {shown}")

        masks = [facts.get("mask_after_release") for facts in rounds]
        waits = sorted(value for facts in rounds if isinstance(value := facts.get("zero_after_ms"), float)
            and facts.get("mask_after_release"))
        report(f"{phase} counts: mask after release not 0 in {sum(1 for mask in masks if mask)} of {len(rounds)}, "
            f"errors {sum(1 for facts in rounds if 'error' in facts)}, key down after release "
            f"{sum(1 for facts in rounds if facts.get('key_after_release'))}, mask not 0 before the round "
            f"{sum(1 for facts in rounds if facts.get('mask_before'))}, under pointer "
            f"{sorted({str(facts.get('under_pointer')) for facts in rounds})}, ms until 0 when not 0 at first {waits}, "
            f"(mask not 0 after release, wm AllowEvents before the release): rounds {table}")
        return allows_seen


# Prints the command line of each program of the session and whether its environment names an EI socket.
def report_programs() -> None:
    for folder in Path("/proc").iterdir():
        if not folder.name.isdigit():
            continue

        try:
            arguments = (folder / "cmdline").read_bytes().split(b"\0")
            environment = (folder / "environ").read_bytes().split(b"\0")
        except OSError:
            continue

        if arguments and Path(arguments[0].decode(errors="replace")).name in SESSION_PROGRAMS:
            names = [entry.decode(errors="replace") for entry in environment if entry.startswith((b"LIBEI", b"EI_"))]
            report(f"program {folder.name}: {' '.join(part.decode(errors='replace') for part in arguments)} "
                f"EI environment {names}")


# Prints the lines of the session's logs that name EI, the portal, XTEST or Xwayland.
def report_session_logs() -> None:
    runtime = os.environ.get("XDG_RUNTIME_DIR")

    if not runtime:
        return

    for log in sorted(Path(runtime).parent.glob("*.txt")):
        lines = [line for line in log.read_text(errors="replace").splitlines() if any(word in line for word in
            LOG_WORDS)]
        report(f"log {log.name}: {len(lines)} lines naming EI, the portal, XTEST or Xwayland: {lines[:20]}")
