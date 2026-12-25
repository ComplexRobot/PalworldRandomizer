# The control of a headless Chromium over the DevTools protocol on a pipe, for the checks of the browser app.
import fcntl
import json
import os
import select
import subprocess
import tempfile
import time

from browser_devtools_error import DevToolsError
from browsers.browser_programs import CHROME_PREFERENCES_FILE

# The folder of the job for the files that a run writes.
TEMP = os.environ["RUNNER_TEMP"]

# The lowest file descriptor that the ends of the pipes to and from Chromium are moved to, above the 3 and 4 that
# Chromium reads and writes the protocol on.
FIRST_PIPE_DESCRIPTOR = 10

# The seconds to wait for the reply to a command: to the first one, which includes the time Chromium takes to start, and
# to a later one. The limits only end a hang.
CHROMIUM_START_SECONDS = 300
COMMAND_SECONDS = 30

# The message of the EOFError for a pipe that Chromium closed, found on reading or on writing.
CLOSED_PIPE = "Chromium closed its pipe"


# A file descriptor that the pipe end moves to, at FIRST_PIPE_DESCRIPTOR or above and closed on exec.
def moved_up(descriptor):
    moved = fcntl.fcntl(descriptor, fcntl.F_DUPFD, FIRST_PIPE_DESCRIPTOR)
    os.set_inheritable(moved, False)
    os.close(descriptor)
    return moved


# A new folder for the user data of Chromium, whose one profile has the preferences.
def user_data(preferences):
    folder = tempfile.mkdtemp(dir=TEMP)
    file_name = os.path.join(folder, CHROME_PREFERENCES_FILE)
    os.makedirs(os.path.dirname(file_name))

    with open(file_name, "w", encoding="utf-8") as file:
        json.dump(preferences, file)

    return folder


# Headless Chromium on a DevTools pipe, which keeps every event that it sent.
class Chromium:
    # Starts Chromium with the further arguments and writes its log to the file log_name.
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
        self._events = []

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
                self._events.append(message)
                continue

            if "error" in message:
                raise DevToolsError(f"{method}: {message['error'].get('message')}")

            return message["result"]

    # The next message of Chromium. Fails with TimeoutError when none is complete at the deadline and with EOFError when
    # Chromium is gone.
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

    # Every event so far, from every page or from the page of the session.
    def events(self, session=None):
        return tuple(event for event in self._events if session in (None, event.get("sessionId")))

    # The parameters of each event of the method, from every page or from the page of the session.
    def events_of(self, method, session=None):
        return [event["params"] for event in self.events(session) if event.get("method") == method]

    # Closes Chromium, or ends its process when it does not answer, and closes its log.
    def stop(self):
        try:
            self.send("Browser.close")
        except (DevToolsError, TimeoutError, EOFError):
            self._process.kill()

        self._process.wait()
        self._log.close()
