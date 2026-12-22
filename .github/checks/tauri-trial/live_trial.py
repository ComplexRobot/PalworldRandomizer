# Live checks of the trial for the desktop host that DESKTOP_APP names, beside those of live_desktop.py: what the host
# tells when one of its processes dies, which processes stay behind, which keys the web view keeps for itself and how
# the system moves the window. Saves pictures of the screen in the folder PICTURES.
import ctypes
import os
import subprocess
import sys
import time
import unittest
from pathlib import Path

import psutil

sys.path.insert(0, str(Path(__file__).parent.parent / "platform-tests"))

from cases.window_button import WindowButton
from driver.key import Key
from driver.point import Point
from driver.show_state import ShowState
from live_desktop import DRAG, EDGE_INSET, DesktopTests, MAC, MODIFIER, UI_SHOWN, WINDOWS

WEB_NAMES = ("msedgewebview2", "WebKitWebProcess", "WebKitNetworkProcess", "com.apple.WebKit")
APP_PROCESS = "PalworldRandomizer.AppProcess"
WAIT_SECONDS = 15
SETTLE_SECONDS = 1.5
CHANGED_SHARE = .01
PICTURES = Path(os.environ["PICTURES"])
HIT_TEST, MAXIMIZE_BUTTON = 0x84, 9
F_KEYS = {"F3": 0x72, "F7": 0x76, "F12": 0x7B}


# The processes of web views, by id.
def web_processes():
    return {one.pid: one for one in psutil.process_iter(["name"]) if (one.info["name"] or "").startswith(WEB_NAMES)}


# The place on an axis of the window to drag: the near edge for -1, the middle for 0 and the far edge for 1.
def edge_point(start, size, side):
    return start + (EDGE_INSET if side < 0 else size / 2 if side == 0 else size - EDGE_INSET - 1)


# Saves a picture of the screen with the name.
def save_screen(name):
    PICTURES.mkdir(parents=True, exist_ok=True)
    subprocess.run([find_bash(), ".github/checks/screenshot.sh", str(PICTURES / f"{name}.png")], check=False)


# Git's Bash on Windows, where the system's own bash is another one.
def find_bash():
    import shutil
    return shutil.which("bash")


class TrialTests(unittest.TestCase):
    setUp = DesktopTests.setUp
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
        time.sleep(2)
        save_screen(self.id().split(".")[-1])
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

    # WebView2's browser process of the killed host still ends and holds its data folder while the next host starts.
    def test_the_host_starts_right_after_it_was_killed(self):
        for number in range(8):
            self.start()
            shown = self.wait_until("The UI", lambda: UI_SHOWN in self.output(), 30)
            self.assertTrue(shown, f"Restart: start {number} right after a kill showed no UI: {self.output()[-400:]}")
            self.host.kill()
            self.host.wait(10)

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
                save_screen(before)
                try:
                    press_chord()
                except Exception as error:
                    kept.append(f"{name}: {error}")
                    print(f"KEY {name}: not sent, {error}")
                    break
                time.sleep(SETTLE_SECONDS)
                save_screen(after)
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

    # A drag of each edge and each corner by DRAG pixels, outward and back, changes the size by that distance.
    def test_each_edge_resizes_the_window(self):
        wrong = []
        with self.session() as session:
            self.wait_for_ui(session)
            window = session.read_window().bounds
            # Makes room for the outward drags on a small screen.
            for side, direction in ((-1, 1), (-1, 1), (1, -1), (1, -1)):
                self.drag(session, Point(edge_point(window.left, window.width, side),
                    edge_point(window.top, window.height, side)), direction)
                time.sleep(.5)
                window = session.read_window().bounds
            for across in (-1, 0, 1):
                for down in (-1, 0, 1):
                    if across == down == 0:
                        continue
                    for direction in (-1, 1):
                        before = session.read_window().bounds
                        start = Point(edge_point(before.left, before.width, across),
                            edge_point(before.top, before.height, down))
                        self.drag(session, start, direction)
                        time.sleep(.5)
                        after = session.read_window().bounds
                        found = (after.width - before.width, after.height - before.height)
                        expected = (across * direction * DRAG, down * direction * DRAG)
                        is_right = all(abs(one - other) <= 2 for one, other in zip(found, expected))
                        print(f"EDGE {across} {down} by {direction * DRAG}: {found}"
                            + ("" if is_right else f", not {expected}"))
                        if not is_right:
                            wrong.append((across, down, direction, found))
        self.assertEqual([], wrong, "Edges: a drag did not resize the window")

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

    # The page drag.html gets the drop of its left half on its right half, with the text that the drag carries.
    @unittest.skipIf("Photino" in os.environ["DESKTOP_APP"], "only the Tauri host has the page drag.html")
    def test_html_drag_and_drop_works_in_the_page(self):
        os.environ["TRIAL_PAGE"] = "drag.html"
        self.addCleanup(os.environ.pop, "TRIAL_PAGE")
        with self.session() as session:
            self.assertTrue(self.wait_until("the page", lambda: UI_SHOWN in self.output(), 60), "Drop: no page")
            time.sleep(1)
            window = session.read_window().bounds
            middle = window.top + window.height / 2
            session.actions.press(Point(window.left + window.width / 4, middle))
            for step in range(1, 21):
                session.actions.move(Point(window.left + window.width * (1 / 4 + step / 40), middle))
                time.sleep(.05)
            time.sleep(.5)
            session.actions.release()
            dropped = self.wait_until("the drop", lambda: "Phase Dropped_card" in self.output(), 5)
            print("DRAG events: " + ", ".join(line.split()[1] for line in self.output().splitlines()
                if line.startswith("Phase Dr")))
            save_screen("drag-and-drop")
        self.assertTrue(dropped, "Drop: the page got no drop of its own element")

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

    # As the test of the ten, but waits until Windows, which animates the change, gives the window its place.
    @unittest.skipUnless(sys.platform == WINDOWS, "only Windows animates the change")
    def test_the_maximize_button_fills_the_free_area_in_time(self):
        from windows import win32
        with self.session() as session:
            before = self.wait_for_ui(session)
            for show_state, bounds in ((ShowState.MAXIMIZED, win32.work_area()), (ShowState.NORMAL, before.bounds)):
                session.actions.click(self.window_button(session, WindowButton.MAXIMIZE).bounds.center)
                self.wait_for_window(session, "click the maximize button", f"a window at {bounds}",
                    lambda window: window.show_state is show_state and window.bounds == bounds)
                time.sleep(1)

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
            button = self.window_button(session, WindowButton.MAXIMIZE).bounds.center
            user32 = ctypes.windll.user32
            user32.WindowFromPoint.restype = ctypes.c_void_p
            user32.SendMessageW.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_size_t, ctypes.c_ssize_t]
            place = (round(button.top) << 16) | round(button.left)
            under = user32.WindowFromPoint(ctypes.c_longlong((round(button.top) << 32) | round(button.left)))
            answer = user32.SendMessageW(under, HIT_TEST, 0, place)
            print(f"SNAP LAYOUTS Windows {sys.getwindowsversion().build}: the hit test of the maximize button is "
                f"{answer}")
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
            self.assertEqual(MAXIMIZE_BUTTON, answer, "Snap layouts: Windows finds no maximize button")


if __name__ == "__main__":
    unittest.main(verbosity=2)
