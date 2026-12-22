# Usage: python3 -B speed.py <starts after the first> <name>=<executable>...
# Measures what the screen shows during the start of each host: when its window first shows the splash, which is a white
# figure with a black edge in its middle, and when the splash gives way to the UI. Starts each host once in the given
# order, which on a fresh machine is its first launch, and then all in turn. Prints for each start the pictures of the
# middle of the window and the phases that the host writes, in milliseconds after the launch, and the medians. Fails,
# with the word Splash, when a start of a Tauri host shows no splash before its web view opened. Needs Pillow and psutil,
# and python-xlib on Linux.
import statistics
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

import psutil

LIMIT_SECONDS = 90
AFTER_SECONDS = 1.0
PAUSE_SECONDS = 1.5
BOX = (200, 160)
RAISED = 40
SPLASH, BLANK, CONTENT = "splash", "blank", "content"


# Takes pictures of the middle of the screen, where each host opens its window.
class ScreenCamera:
    def __init__(self):
        from PIL import ImageGrab
        self._grab = ImageGrab.grab
        width, height = self.screen_size()
        left, top = (width - BOX[0]) // 2, (height - BOX[1]) // 2 - RAISED
        self._box = (left, top, left + BOX[0], top + BOX[1])

    def screen_size(self):
        if sys.platform == "darwin":
            from macos_screen import points
            return points()
        return self._grab().size

    def picture(self, _):
        return self._grab(self._box).convert("L")


# Takes pictures of the middle of the window of the process from the X server.
class WindowCamera:
    def __init__(self):
        from Xlib import X, display
        self._x = X
        self._display = display.Display()
        self._display.set_error_handler(lambda *_: None)

    def picture(self, process_id):
        from PIL import Image
        window = self._window(process_id)
        if window is None:
            return None
        size = window.get_geometry()
        left, top = (size.width - BOX[0]) // 2, (size.height - BOX[1]) // 2 - RAISED
        found = window.get_image(left, top, *BOX, self._x.ZPixmap, 0xffffffff)
        return Image.frombytes("RGB", BOX, found.data, "raw", "BGRX").convert("L")

    def _window(self, process_id):
        root = self._display.screen().root
        listed = root.get_full_property(self._display.intern_atom("_NET_CLIENT_LIST"), self._x.AnyPropertyType)
        for identifier in listed.value if listed else ():
            window = self._display.create_resource_object("window", identifier)
            owner = window.get_full_property(self._display.intern_atom("_NET_WM_PID"), self._x.AnyPropertyType)
            if owner and owner.value[0] == process_id:
                return window
        return None


# What the picture shows.
def kind(picture):
    values = picture.histogram()
    count = sum(values)
    white, dark = sum(values[230:]) / count, sum(values[:40]) / count
    low, high = picture.getextrema()
    if .3 < white < .9 and dark > .08:
        return SPLASH
    return f"{BLANK} {low}" if high - low < 8 else CONTENT


# Starts the host once. Returns the phases it wrote and the changes of the pictures.
def start(name, executable, camera, label):
    changes, stop = [], threading.Event()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        path = Path(folder, "output.txt")
        with open(path, "wb") as output:
            before = None
            try:
                before = kind(camera.picture(0))
            except Exception:
                pass
            launched = time.time()
            process = psutil.Popen([executable], stdin=subprocess.DEVNULL, stdout=output, stderr=subprocess.STDOUT)

        def watch():
            last, pictures = before, 0
            while not stop.is_set():
                try:
                    picture = camera.picture(process.pid)
                    at = time.time()
                    shown = kind(picture) if picture else last
                except Exception:
                    time.sleep(.005)
                    continue
                pictures += 1
                if shown != last:
                    changes.append((round((at - launched) * 1000), shown))
                    last = shown
                time.sleep(.004)
            changes.append((pictures, "pictures"))

        watcher = threading.Thread(target=watch)
        watcher.start()
        phases = {}
        while "UIShown" not in phases:
            lines = [line.split() for line in path.read_text("utf-8", errors="replace").split("\n")[:-1]]
            phases = {line[1]: round(int(line[2]) - launched * 1000) for line in lines if line[:1] == ["Phase"]}
            if process.poll() is not None or time.time() - launched > LIMIT_SECONDS:
                stop.set()
                sys.exit(f"::error::{name} showed no UI: exit code {process.poll()}: {path.read_text()}")
            time.sleep(.02)
        time.sleep(AFTER_SECONDS)
        lines = [line.split() for line in path.read_text("utf-8", errors="replace").split("\n")[:-1]]
        phases = {line[1]: round(int(line[2]) - launched * 1000) for line in lines if line[:1] == ["Phase"]}
        stop.set()
        watcher.join()
        tree = [process, *process.children(recursive=True)]
        memory = {}
        for one in tree:
            try:
                memory[one.name()] = memory.get(one.name(), 0) + one.memory_full_info().uss // 1048576
            except psutil.Error:
                pass
        for one in reversed(tree):
            try:
                one.kill()
            except psutil.Error:
                pass
        psutil.wait_procs(tree, timeout=10)
    time.sleep(PAUSE_SECONDS)
    phases["screen:splash"] = next((at for at, shown in changes if shown == SPLASH), None)
    after = [at for at, shown in changes if shown == CONTENT and at > (phases["screen:splash"] or 0)]
    phases["screen:UI"] = after[-1] if after else None
    print(f"{label} {name}: screen before {before}: "
        + ", ".join(f"{at} {shown}" for at, shown in changes[:-1]) + f" ({changes[-1][0]} pictures) | "
        + ", ".join(f"{phase} {at}" for phase, at in sorted(phases.items(), key=lambda one: one[1] or 0)
            if not phase.startswith("screen"))
        + f" | MiB of own memory {memory}, together {sum(memory.values())}", flush=True)
    return phases


# Prints the visible windows on Windows from the front to the back, to tell which one covers a splash.
def save_window_order(name, number):
    if sys.platform == "win32":
        sys.path.insert(0, str(Path(__file__).parent.parent / "platform-tests"))
        from windows import win32
        print(f"ORDER after {name} {number}: "
            + "; ".join(win32.describe(one) for one in win32.top_level_windows() if win32.is_visible(one)))


def main(count, *hosts):
    hosts = [host.split("=", 1) for host in hosts]
    camera = WindowCamera() if sys.platform == "linux" else ScreenCamera()
    starts = {name: [] for name, _ in hosts}
    faults = []
    print(f"{psutil.cpu_count()} processors, {psutil.virtual_memory().total // 1073741824} GiB")
    for number in range(int(count) + 1):
        for name, executable in hosts:
            phases = start(name, str(Path(executable).resolve()), camera, "FIRST" if number == 0 else f"later {number}")
            if number > 0:
                starts[name].append(phases)
            shown = phases["screen:splash"]
            if "WebViewOpened" in phases and (shown is None or "SplashDrawn" not in phases):
                save_window_order(name, number)
                faults.append(f"{name}, start {number}: {shown}")
    for name, _ in hosts:
        names = [phase for phase in starts[name][0]]
        medians = {phase: statistics.median([one[phase] for one in starts[name] if one.get(phase) is not None] or [-1])
            for phase in names}
        print(f"MEDIAN of {count} later starts, {name}: "
            + ", ".join(f"{phase} {at:.0f}" for phase, at in sorted(medians.items(), key=lambda one: one[1])))
    if faults:
        sys.exit("::error::Splash: a start showed no splash of the host's own: " + "; ".join(faults))
    print("Splash: every start of a Tauri host showed the splash that the host draws.")


main(*sys.argv[1:])
