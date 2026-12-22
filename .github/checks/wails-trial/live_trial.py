# Live checks of the trial for the desktop host that DESKTOP_APP names, beside those of live_desktop.py: what the host
# tells when one of its processes dies, which processes stay behind, which keys the web view keeps for itself and how
# the system moves the window. Saves pictures of the screen in the folder PICTURES.
import ctypes
import os
import subprocess
import sys
import time
import unittest
from ctypes import wintypes
from pathlib import Path

import psutil

sys.path.insert(0, str(Path(__file__).parent.parent / "platform-tests"))

from cases.window_button import WindowButton
from clear_screen import clear_screen
from driver.key import Key
from driver.point import Point
from driver.show_state import ShowState
from live_desktop import DRAG, DesktopTests, MAC, MODIFIER, UI_SHOWN, WINDOWS, place

if sys.platform == "linux":
    from linux_variants import install
    install()

WEB_NAMES = ("msedgewebview2", "WebKitWebProcess", "WebKitNetworkProcess", "com.apple.WebKit")
APP_PROCESS = "PalworldRandomizer.AppProcess"
WAIT_SECONDS = 15
SETTLE_SECONDS = 1.5
CHANGED_SHARE = .01
PICTURES = Path(os.environ["PICTURES"])
F_KEYS = {"F3": 0x72, "F7": 0x76, "F12": 0x7B}


# The processes of web views, by id.
def web_processes():
    return {one.pid: one for one in psutil.process_iter(["name"]) if (one.info["name"] or "").startswith(WEB_NAMES)}


# Saves a picture of the screen with the name.
def save_screen(name, window=None):
    PICTURES.mkdir(parents=True, exist_ok=True)
    if window:
        # Xwayland has no picture of the whole screen.
        subprocess.run(f"xwd -silent -id {window} | convert xwd:- 'png:{PICTURES / name}.png'", shell=True, check=True)
        return
    subprocess.run([find_bash(), ".github/checks/screenshot.sh", str(PICTURES / f"{name}.png")], check=False)


# Git's Bash on Windows, where the system's own bash is another one.
def find_bash():
    import shutil
    return shutil.which("bash")


class TrialTests(unittest.TestCase):
    def setUp(self):
        clear_screen()
        DesktopTests.setUp(self)

    session = DesktopTests.session
    wait_for_ui = DesktopTests.wait_for_ui
    wait_for_search_box = DesktopTests.wait_for_search_box
    wait_for_window = DesktopTests.wait_for_window
    controls = DesktopTests.controls
    window_button = DesktopTests.window_button
    move_area = DesktopTests.move_area
    drag = DesktopTests.drag

    # Starts the host and waits until its UI shows. Sets host and started, the processes that came with it.
    def start(self):
        web_before, own_before = web_processes(), {one.pid for one in psutil.Process().children()}
        self.target.app.start()
        self.addCleanup(self.target.app.stop)
        self.wait_until("the UI", lambda: UI_SHOWN in self.output(), 60)
        time.sleep(1)
        self.host, = [one for one in psutil.Process().children() if one.pid not in own_before]
        web = [one for pid, one in web_processes().items() if pid not in web_before]
        self.started = {one.pid: one for one in [*self.host.children(recursive=True), *web]}
        print("Processes: " + ", ".join(f"{one.name()} {one.pid}" for one in [self.host, *self.started.values()]))

    def output(self):
        return "".join(self.target.app.logs().values())

    def wait_until(self, what, holds, seconds=WAIT_SECONDS):
        started = time.time()
        while not holds():
            if time.time() - started > seconds:
                return False
            time.sleep(.05)
        print(f"{what} after {time.time() - started:.2f} s")
        return True

    # The started processes whose name or command line holds the text.
    def named(self, text, argument=""):
        return [one for one in self.started.values() if one.is_running() and text in one.name()
            and argument in " ".join(one.cmdline() if argument else [])]

    def check_none_left(self, when):
        self.wait_until(f"No process left {when}", lambda: not any(one.is_running() for one in self.started.values()))
        left = [f"{one.name()} {one.pid}" for one in self.started.values() if one.is_running()]
        self.assertEqual([], left, f"Leftover: processes still run {when}")

    def check_told_of_web_end(self, victims):
        self.assertTrue(victims, "no web process found")
        for one in victims:
            one.kill()
        told = self.wait_until("The host told of the end", lambda: "Ended web view process" in self.output())
        back = self.wait_until("The UI showed again", lambda: self.output().count(UI_SHOWN) > 1)
        time.sleep(1)
        save_screen(self.id().split(".")[-1])
        print("Back: " + ("the page draws its UI again" if back else "the page does not come back"))
        print("The host runs on" if self.host.is_running() else "The host ended")
        print("Told: " + "; ".join(line for line in self.output().splitlines() if line.startswith("Ended")))
        self.assertTrue(told, "Web end: the host wrote no line about the ended web process")

    def test_end_of_the_page_process_is_told(self):
        self.start()
        name, argument = ("msedgewebview2", "--type=renderer") if sys.platform == WINDOWS else \
            ("com.apple.WebKit.WebContent", "") if sys.platform == MAC else ("WebKitWebProcess", "")
        self.check_told_of_web_end(self.named(name, argument))

    @unittest.skipUnless(sys.platform == WINDOWS, "only WebView2 has a browser process")
    def test_end_of_the_browser_process_is_told(self):
        self.start()
        self.check_told_of_web_end([one for one in self.named("msedgewebview2") if "--type=" not in
            " ".join(one.cmdline())])

    def test_end_of_the_app_process_ends_the_host(self):
        self.start()
        victims = self.named(APP_PROCESS)
        if not victims:
            self.skipTest("the host has no app process")
        victims[0].kill()
        told = self.wait_until("The host told of the end", lambda: "Ended app process" in self.output())
        self.assertTrue(told, "App end: the host wrote no line about the ended app process")
        self.wait_until("The host ended", lambda: not self.target.app.is_running())
        self.assertFalse(self.target.app.is_running(), "App end: the host still runs")
        self.check_none_left("after the app process died")

    def test_no_process_stays_after_the_host_was_killed(self):
        self.start()
        self.host.kill()
        self.check_none_left("after the host was killed")

    def test_no_process_stays_after_the_window_closed(self):
        self.start()
        with_buttons = self.target.control_reader
        from cases.locators import Locators
        close = None
        for _ in range(50):
            try:
                close = Locators(with_buttons.read_controls()).window_button(WindowButton.CLOSE)
                break
            except Exception:
                time.sleep(.2)
        self.target.input_device.move_pointer(close.bounds.center)
        from driver.mouse_button import MouseButton
        self.target.input_device.click(MouseButton.LEFT, 1)
        self.check_none_left("after the window closed")

    # No key opens anything of the browser: the picture of the window stays the same after each.
    def test_keys_of_the_browser_do_nothing(self):
        from PIL import Image, ImageChops
        chords = [(MODIFIER, "f"), (MODIFIER, "p"), (MODIFIER, "g"), (MODIFIER, "j"), (MODIFIER, "u"),
            (MODIFIER, Key.SHIFT, "i"), (MODIFIER, "r"), (MODIFIER, "="), (Key.ALT, Key.LEFT)]
        kept = []
        with self.session() as session:
            self.wait_for_ui(session)
            named = [("+".join(getattr(key, "value", key) for key in chord),
                lambda chord=chord: session.actions.press_keys(*chord)) for chord in chords]
            if sys.platform == WINDOWS:
                def press(code):
                    ctypes.windll.user32.keybd_event(code, 0, 0, 0)
                    ctypes.windll.user32.keybd_event(code, 0, 2, 0)
                named += [(name, lambda code=code: press(code)) for name, code in F_KEYS.items()]
            for name, press_chord in named:
                before, after = f"key-{name}-before", f"key-{name}"
                window = sys.platform == "linux" and self.target.window_reader._windows.only_window(
                    self.target.app.process_id)
                save_screen(before, window)
                try:
                    press_chord()
                except Exception as error:
                    kept.append(f"{name}: {error}")
                    print(f"KEY {name}: not sent, {error}")
                    break
                time.sleep(SETTLE_SECONDS)
                save_screen(after, window)
                pictures = [Image.open(PICTURES / f"{one}.png").convert("L") for one in (before, after)]
                changed = ImageChops.difference(*pictures).point(lambda level: 255 if level > 24 else 0)
                share = changed.histogram()[255] / (changed.width * changed.height)
                print(f"KEY {name}: {share:.2%} of the screen changed")
                if share > CHANGED_SHARE:
                    kept.append(f"{name} ({share:.1%})")
                    if sys.platform == WINDOWS:
                        ctypes.windll.user32.keybd_event(0x1B, 0, 0, 0)
                        ctypes.windll.user32.keybd_event(0x1B, 0, 2, 0)
                        time.sleep(1)
                else:
                    (PICTURES / f"{after}.png").unlink()
                (PICTURES / f"{before}.png").unlink()
        self.assertEqual([], kept, "Browser keys: the web view acted on keys")

    # Neither the host nor a process that came with it listens on a port.
    def test_no_port_is_open(self):
        self.start()
        found, unread = [], []
        for one in [self.host, *self.started.values()]:
            try:
                found += [(one.name(), link.type.name, link.laddr, link.status)
                    for link in one.net_connections(kind="inet")]
            except psutil.Error as error:
                unread.append(f"{error}")
        print(f"PORTS of {len(self.started) + 1} processes: {found}, not read: {unread}")
        self.assertEqual([], [one for one in found if one[3] == psutil.CONN_LISTEN], "Ports: a process listens")

    # A drag of each edge and corner into the window moves that edge alone. The window may miss the way of the pointer's
    # first step, because the page tells the host of the drag while the pointer moves on.
    def test_a_drag_of_each_edge_resizes(self):
        sides = ((0, 1), (1, 0), (0, -1), (-1, 0), (1, 1), (1, -1), (-1, -1), (-1, 1))
        # Under xfwm4 a window of any host ignores most drags after the first, so each gets a window of its own.
        groups = [[side] for side in sides] if os.environ.get("TRIAL_EACH") else [sides]
        wrong = []
        for group in groups:
            if wrong and "TRIAL_FAULT" in os.environ:
                # The press at a later corner would reach the close button.
                break
            with self.session() as session:
                self.wait_for_ui(session)
                if sys.platform == WINDOWS:
                    # Away from the task bar, which would cover the lower edge.
                    ctypes.windll.user32.SetWindowPos(self.target.app.window_handle(), 0, 10, 5, 1000, 700, 0x14)
                for side in group:
                    if not self.is_resized_by_drag(session, *side):
                        wrong.append(side)
                        if "TRIAL_FAULT" in os.environ:
                            break
        self.assertEqual([], wrong, "Edges: a drag did not move its edge")

    def is_resized_by_drag(self, session, across, down):
        left, top, width, height = place(session.read_window())
        edge = Point(*(begin + size / 2 if side == 0 else begin + 2 if side < 0 else begin + size - 3
            for begin, size, side in ((left, width, across), (top, height, down))))
        session.actions.press(edge)
        for step in range(1, 5):
            way = DRAG * step / 4
            session.actions.move(Point(edge.left - across * way, edge.top - down * way))
            time.sleep(.05)
        session.actions.release()
        time.sleep(1)
        shown = place(session.read_window())
        expected = (left + DRAG if across < 0 else left, top + DRAG if down < 0 else top,
            width - DRAG * abs(across), height - DRAG * abs(down))
        most = max(abs(one - other) for one, other in zip(shown, expected))
        print(f"EDGE {across},{down}: {most} pixels off, from {(left, top, width, height)} to {shown}")
        return most <= DRAG / 4

    # Without WebView2 the host names it in a message of the system.
    @unittest.skipIf(sys.platform != WINDOWS or "Photino" in os.environ["DESKTOP_APP"], "only for Wails on Windows")
    def test_missing_webview2_is_explained(self):
        from windows import win32
        fault = os.environ.get("TRIAL_FAULT", "no-webview2")
        host = subprocess.Popen([os.environ["DESKTOP_APP"]], env=os.environ | {"TRIAL_FAULT": fault})
        self.addCleanup(host.kill)
        time.sleep(6)
        save_screen("missing-webview2")
        shown = [win32.describe(handle) for handle in win32.top_level_windows()
            if win32.is_visible(handle) and win32.window_process_id(handle) == host.pid]
        texts = []
        for handle in win32.top_level_windows():
            if win32.window_process_id(handle) == host.pid and win32.is_visible(handle):
                child = 0
                while child := ctypes.windll.user32.FindWindowExW(handle, child, "Static", None):
                    text = ctypes.create_unicode_buffer(2000)
                    ctypes.windll.user32.GetWindowTextW(child, text, 2000)
                    texts.append(text.value)
        print(f"WITHOUT WEBVIEW2 windows {shown}, texts {texts}, exit code {host.poll()}")
        self.assertTrue(any("WebView2 Runtime" in text for text in texts), "WebView2 message: the host shows none")

    # A drag of the move area to the top of the screen maximizes the window, as the system does with every window.
    def test_a_drag_to_the_top_maximizes(self):
        with self.session() as session:
            self.wait_for_ui(session)
            start = self.move_area(session)
            session.actions.press(start)
            for step in range(1, 16):
                session.actions.move(Point(start.left - 6 * step, start.top + (0 - start.top) * step / 15))
                time.sleep(.04)
            time.sleep(1)
            save_screen("drag-to-top")
            session.actions.release()
            self.wait_for_window(session, "drag to the top", "a maximized window",
                lambda window: window.show_state is ShowState.MAXIMIZED)

    @unittest.skipUnless(sys.platform == WINDOWS, "Windows snaps by these keys")
    def test_windows_and_left_snaps_the_window(self):
        from windows import win32
        with self.session() as session:
            self.wait_for_ui(session)
            session.actions.press_keys(Key.COMMAND, Key.LEFT)
            area = win32.work_area()
            time.sleep(1.5)
            save_screen("snap-left")
            window = session.read_window().bounds
            print(f"SNAP work area {area}, window {window}")
            self.assertTrue(abs(window.left - area.left) <= 1 and abs(window.top - area.top) <= 1
                and abs(window.width - area.width / 2) <= 2 and abs(window.height - area.height) <= 2,
                f"Snap: the window is at {window}, not on the left half of {area}")

    # Shows what the system offers for the maximize button under the pointer and for the Windows key with Z.
    @unittest.skipUnless(sys.platform == WINDOWS, "only Windows has snap layouts")
    def test_snap_layouts_open(self):
        from windows import win32
        with self.session() as session:
            self.wait_for_ui(session)
            shown = {}
            before = {handle for handle in win32.top_level_windows() if win32.is_visible(handle)}
            session.actions.move(self.window_button(session, WindowButton.MAXIMIZE).bounds.center)
            time.sleep(3)
            save_screen("snap-hover")
            pointer = wintypes.POINT()
            ctypes.windll.user32.GetCursorPos(ctypes.byref(pointer))
            below = ctypes.windll.user32.WindowFromPoint(pointer)
            hit = ctypes.windll.user32.SendMessageW(below, 0x0084, 0, pointer.y << 16 | pointer.x)
            print(f"SNAP hit test of {win32.describe(below)} at the maximize button: {hit}, the button is 9")
            shown["hover"] = [win32.describe(handle) for handle in win32.top_level_windows()
                if win32.is_visible(handle) and handle not in before]
            session.actions.move(Point(5, 5))
            time.sleep(1)
            session.actions.press_keys(Key.COMMAND, "z")
            time.sleep(2)
            save_screen("snap-win-z")
            shown["Win+Z"] = [win32.describe(handle) for handle in win32.top_level_windows()
                if win32.is_visible(handle) and handle not in before]
            print(f"SNAP LAYOUTS new windows: {shown}")
            if os.environ.get("TRIAL_SNAP"):
                self.assertEqual(9, hit, "Snap layouts: Windows finds no maximize button there")


if __name__ == "__main__":
    unittest.main(verbosity=2)
