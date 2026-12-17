# Trial only, never landed. A separate X client, started by linux_live_release_proof.py, that can hold one button
# press of a live test in a synchronous passive grab on the root window and then replay it. While the press is held,
# the X server queues the pointer's later events, and the window manager's own grab on the app window, with the window
# manager's ReplayPointer, only acts once this client has replayed the press. A RECORD context on two more connections
# of this client lists, in the order the X server handled them, the driver's XTEST requests, every AllowEvents request,
# the replies to the test connection's QueryPointer requests and the device events.
#
# Commands, one per line on standard input:
#   begin <grab 0|1> <hold 0|1> <button> <occurrence> <driver id base> <test id base>
#       Grab every press with a replay at once, or ungrab for 0. With hold 1, hold the occurrence-th press of the
#       button until the test has read the pointer once after the driver's next pointer input, or 20 seconds passed.
#   end     replay a press still held, then print the test's result as one JSON line after "result ".
#   quit    replay a press still held, ungrab and exit.
import json
import os
import select
import sys
import threading
import time

from Xlib import X, error
from Xlib.display import Display
from Xlib.ext import record

HOLD_LIMIT_SECONDS = 20.0
LOOP_SECONDS = 0.001
SETTLE_SECONDS = 0.15
FAKE_INPUT = 2
ALLOW_EVENTS = 35
QUERY_POINTER = 38
REPLY = 1
POINTER_INPUTS = (X.ButtonRelease, X.MotionNotify)
TOKEN_LIMIT = 60
INPUT_NAMES = {2: "KeyDown", 3: "KeyUp", 4: "ButtonDown", 5: "ButtonUp", 6: "Motion"}
ALLOW_MODES = {0: "AsyncPointer", 1: "SyncPointer", 2: "ReplayPointer", 3: "AsyncKeyboard", 4: "SyncKeyboard",
    5: "ReplayKeyboard", 6: "AsyncBoth", 7: "SyncBoth"}


# Writes one line to standard output at once.
def say(text: str) -> None:
    sys.stdout.write(f"{text}\n")
    sys.stdout.flush()


# The signed 16-bit number at the offset.
def signed(data: bytes, offset: int) -> int:
    return int.from_bytes(data[offset:offset + 2], "little", signed=True)


# A RECORD context that keeps every recorded protocol element with its category, the id base of its client, the
# server time and its bytes.
class Recorder:
    # Starts recording on two connections of its own.
    def __init__(self, xtest_major: int) -> None:
        self.elements: list[tuple[int, int, int, bytes]] = []
        self.error = ""
        self._control = Display()
        self._data = Display()
        self._started = threading.Event()
        self._context = self._data.record_create_context(record.FromServerTime | record.FromClientTime,
            [record.AllClients], [{
                "core_requests": (ALLOW_EVENTS, ALLOW_EVENTS),
                "core_replies": (QUERY_POINTER, QUERY_POINTER),
                "ext_requests": (xtest_major, xtest_major, FAKE_INPUT, FAKE_INPUT),
                "ext_replies": (0, 0, 0, 0),
                "delivered_events": (0, 0),
                "device_events": (X.ButtonPress, X.MotionNotify),
                "errors": (0, 0),
                "client_started": False,
                "client_died": False,
            }])
        self._data.sync()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

        if not self._started.wait(10) or self.error:
            raise RuntimeError(f"RECORD did not start: {self.error}")

    # Stops recording and closes both connections.
    def close(self) -> None:
        self._control.record_disable_context(self._context)
        self._control.sync()
        self._thread.join(10)
        self._control.close()
        self._data.close()

    # Receives the recorded protocol until recording stops.
    def _run(self) -> None:
        try:
            self._data.record_enable_context(self._context, self._take)
        except Exception as failure:
            self.error = f"{type(failure).__name__}: {failure}"
            self._started.set()

    # Keeps each protocol element of the reply: a request by its length field, a reply by its length field, a device
    # event as 32 bytes, each after its 4 bytes of server time.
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

            if category == record.FromClient:
                size = int.from_bytes(data[start + 2:start + 4], "little") * 4
            elif data[start] == REPLY:
                size = 32 + int.from_bytes(data[start + 4:start + 8], "little") * 4
            else:
                size = 32

            if size == 0:
                break

            self.elements.append((category, base, stamp, data[start:start + size]))
            position = start + size


# One recorded protocol element, read.
class Token:
    # Reads the element. Names its client from names, by id base.
    def __init__(self, element: tuple[int, int, int, bytes], names: dict[int, str], xtest_major: int) -> None:
        category, base, self.stamp, data = element
        self.who = names.get(base, f"{base:#x}")
        self.kind = ""
        self.detail = 0
        self.button = 0
        self.left = 0
        self.top = 0
        self.mask = 0

        if category == record.FromClient and data[0] == xtest_major:
            self.kind, self.detail = "input", data[4]
            self.name = f"{INPUT_NAMES.get(data[4], data[4])}{data[5]}"
            self.button = data[5]
            self.left, self.top = signed(data, 24), signed(data, 26)
        elif category == record.FromClient:
            self.kind = "allow"
            self.name = f"AllowEvents-{ALLOW_MODES.get(data[1], data[1])}"
        elif data[0] == REPLY:
            self.kind = "read"
            self.left, self.top = signed(data, 16), signed(data, 18)
            self.mask = int.from_bytes(data[24:26], "little")
            self.name = f"QueryPointer[mask {self.mask} at {self.left},{self.top}]"
        else:
            self.kind = "device"
            self.detail = data[0] & 0x7F
            self.left, self.top = signed(data, 20), signed(data, 22)
            self.name = f"device-{INPUT_NAMES.get(self.detail, self.detail)}{data[1]}({self.left},{self.top})"

    # The token as text, its server time counted from zero.
    def text(self, zero: int) -> str:
        return f"{self.who}:{self.name}@{self.stamp - zero}"


# The grab, the hold and the trace of one test after another.
class Fixture:
    # Connects, finds the window manager's id base and starts recording.
    def __init__(self) -> None:
        self.grab = Display()
        self.root = self.grab.screen().root
        self.xtest_major = self.grab.query_extension("XTEST").major_opcode
        info = self.grab.display.info
        check = self.root.get_full_property(self.grab.intern_atom("_NET_SUPPORTING_WM_CHECK"),
            X.AnyPropertyType).value[0]
        self.fixed_names = {info.resource_id_base: "fixture", check & ~info.resource_id_mask: "wm"}
        self.names = dict(self.fixed_names)
        self.recorder = Recorder(self.xtest_major)
        self.grabbed = False
        self.hold = False
        self.button = 0
        self.occurrence = 0
        self.counts: dict[int, int] = {}
        self.held: tuple[int, float] | None = None
        self.release_reason = ""
        self.held_seconds: float | None = None
        self.mark = 0

    # Runs one command. Returns false for quit.
    def command(self, fields: list[str]) -> bool:
        if fields[0] == "begin":
            self.begin(fields[1:])
            say("begun")
        elif fields[0] == "end":
            self.end()
            say("ended")
        elif fields[0] == "quit":
            return False

        return True

    # Starts a test: sets the grab and the hold, names the driver's and the test's connections.
    def begin(self, fields: list[str]) -> None:
        grab, hold, button, occurrence = (int(field) for field in fields[:4])
        self.names = dict(self.fixed_names)
        self.names[int(fields[4])] = "driver"
        self.names[int(fields[5])] = "test"
        self.set_grab(bool(grab))
        self.hold = bool(hold)
        self.button = button
        self.occurrence = occurrence
        self.counts = {}
        self.held = None
        self.release_reason = ""
        self.held_seconds = None
        self.mark = len(self.recorder.elements)

    # Grabs every button with any modifiers on the root window synchronously, or ungrabs.
    def set_grab(self, wanted: bool) -> None:
        if wanted == self.grabbed:
            return

        catch = error.CatchError()

        if wanted:
            self.root.grab_button(X.AnyButton, X.AnyModifier, False, X.ButtonPressMask | X.ButtonReleaseMask,
                X.GrabModeSync, X.GrabModeAsync, X.NONE, X.NONE, onerror=catch)
        else:
            self.root.ungrab_button(X.AnyButton, X.AnyModifier, onerror=catch)

        self.grab.sync()

        if catch.get_error():
            raise RuntimeError(f"the root button grab {'failed' if wanted else 'did not end'}: {catch.get_error()}")

        self.grabbed = wanted

    # Takes the events of the grab: holds the planned press, replays every other press at once.
    def take_events(self) -> None:
        while self.grab.pending_events():
            event = self.grab.next_event()

            if event.type != X.ButtonPress:
                continue

            self.counts[event.detail] = self.counts.get(event.detail, 0) + 1

            if self.hold and event.detail == self.button and self.counts[event.detail] == self.occurrence:
                self.held = (event.time, time.monotonic())
            else:
                self.grab.allow_events(X.ReplayPointer, event.time)
                self.grab.flush()

    # Replays the held press once the trace shows the test's first read after the next pointer input, or once the
    # hold limit passed.
    def check_hold(self) -> None:
        if self.held is None:
            return

        if self.analyse()["read"] is not None:
            self.replay("condition")
        elif time.monotonic() - self.held[1] > HOLD_LIMIT_SECONDS:
            self.replay("limit")

    # Replays the held press.
    def replay(self, reason: str) -> None:
        if self.held is None:
            return

        self.grab.allow_events(X.ReplayPointer, self.held[0])
        self.grab.sync()
        self.release_reason = reason
        self.held_seconds = round(time.monotonic() - self.held[1], 4)
        self.held = None

    # Ends a test: replays a press still held, waits for the trace to settle and prints the result.
    def end(self) -> None:
        self.replay("end")
        time.sleep(SETTLE_SECONDS)
        found = self.analyse()
        found["release_reason"] = self.release_reason
        found["held_seconds"] = self.held_seconds
        found["grabbed"] = self.grabbed
        found["hold"] = self.hold
        say(f"result {json.dumps(found)}")

    # Finds in the trace of the test the planned press of the driver, the driver's next pointer input, the test's first
    # read after it, and the first AllowEvents of this client and of the window manager after the press.
    def analyse(self) -> dict[str, object]:
        tokens = [Token(element, self.names, self.xtest_major) for element in self.recorder.elements[self.mark:]]
        tokens = [token for token in tokens if token.kind != "read" or token.who == "test"]
        presses = [index for index, token in enumerate(tokens) if token.who == "driver" and token.kind == "input"
            and token.detail == X.ButtonPress and token.button == self.button]
        found: dict[str, object] = {"press": None, "input": None, "read": None, "stale": None,
            "fixture_allow": None, "wm_allow": None, "wm_allow_after_read": None, "trace": ""}

        if len(presses) < self.occurrence:
            return found

        start = presses[self.occurrence - 1]
        zero = tokens[start].stamp
        found["press"] = zero
        after = tokens[start + 1:]
        found["trace"] = " ".join(token.text(zero) for token in tokens[start:start + TOKEN_LIMIT])
        fixture_allow = next((token for token in after if token.who == "fixture" and token.kind == "allow"), None)
        found["fixture_allow"] = None if fixture_allow is None else fixture_allow.stamp - zero
        wm_index = next((index for index, token in enumerate(after) if token.who == "wm" and token.kind == "allow"),
            None)
        found["wm_allow"] = None if wm_index is None else after[wm_index].stamp - zero
        input_index = next((index for index, token in enumerate(after) if token.who == "driver"
            and token.kind == "input" and token.detail in POINTER_INPUTS), None)

        if input_index is None:
            return found

        pointer_input = after[input_index]
        found["input"] = {"name": pointer_input.name, "at": pointer_input.stamp - zero, "left": pointer_input.left,
            "top": pointer_input.top}
        read_index = next((index for index, token in enumerate(after) if index > input_index
            and token.kind == "read"), None)

        if read_index is None:
            return found

        read = after[read_index]
        found["read"] = {"at": read.stamp - zero, "mask": read.mask, "left": read.left, "top": read.top}
        found["stale"] = ((read.mask & (1 << (pointer_input.button + 7))) != 0
            if pointer_input.detail == X.ButtonRelease
            else (read.left, read.top) != (pointer_input.left, pointer_input.top))
        found["wm_allow_after_read"] = None if wm_index is None else wm_index > read_index
        return found

    # Replays a press still held, ungrabs and stops recording.
    def close(self) -> None:
        self.replay("quit")
        self.set_grab(False)
        self.recorder.close()
        self.grab.close()


# Runs the commands from standard input until quit or its end.
def main() -> None:
    fixture = Fixture()
    say("ready")
    pending = b""
    command_input = sys.stdin.fileno()

    try:
        while True:
            readable, _, _ = select.select([command_input, fixture.grab.fileno()], [], [], LOOP_SECONDS)

            if command_input in readable:
                chunk = os.read(command_input, 4096)

                if not chunk:
                    return

                pending += chunk

                while b"\n" in pending:
                    line, pending = pending.split(b"\n", 1)

                    if line.strip() and not fixture.command(line.decode().split()):
                        return

            fixture.take_events()
            fixture.check_hold()
    finally:
        fixture.close()


main()
