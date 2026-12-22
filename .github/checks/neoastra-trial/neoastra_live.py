# Live checks of the NeoAstra trial beside those of live_trial.py, for the desktop host that DESKTOP_APP names: which
# ports its processes hold open, whether each edge resizes the window, the editing keys, the snap layouts of the buttons
# that NeoAstra draws, and what the user sees where WebView2 is missing.
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

import psutil

import live_trial
from cases.window_button import WindowButton
from driver.point import Point
from driver.role import Role
from driver.show_state import ShowState
from live_desktop import EDGE_INSET, MODIFIER, TYPED, WINDOWS, place
from live_trial import save_screen

STEP = 20
LOST = 6
WM_NCHITTEST = 0x84
HIT_BUTTONS = [8, 9, 20]  # HTMINBUTTON, HTMAXBUTTON, HTCLOSE
EDGES = {"Left": (0, .5), "Top": (.5, 0), "Right": (1, .5), "Bottom": (.5, 1), "Left Top": (0, 0),
    "Right Top": (1, 0), "Left Bottom": (0, 1), "Right Bottom": (1, 1)}


class NeoAstraTests(live_trial.TrialTests):
    def test_no_port_is_open(self):
        self.start()
        time.sleep(2)
        held = []
        for one in [self.host, *self.started.values()]:
            try:
                sockets = one.net_connections(kind="inet")
            except psutil.Error as error:
                print(f"PORTS {one.pid}: not readable, {error}")
                continue
            print(f"PORTS {one.name()} {one.pid}: {len(sockets)} sockets of the network")
            held += [f"{one.name()} {socket.status} {socket.laddr}" for socket in sockets]
        print(f"PORTS all: {held}")
        self.assertEqual([], [one for one in held if "LISTEN" in one], "Port: a process listens")

    # Drags each edge and each corner inwards and checks that just those edges moved, by the distance of the drag or
    # by up to LOST pixels less, which the pointer moves before the system takes over.
    def test_each_edge_resizes(self):
        failed = []
        with self.session() as session:
            self.wait_for_ui(session)
            for name, (across, down) in EDGES.items():
                left, top, width, height = place(session.read_window())
                x = left + EDGE_INSET + across * (width - 2 * EDGE_INSET - 1)
                y = top + EDGE_INSET + down * (height - 2 * EDGE_INSET - 1)
                step_x, step_y = STEP * (across == 0) - STEP * (across == 1), STEP * (down == 0) - STEP * (down == 1)
                session.actions.press(Point(x, y))
                for part in range(1, 5):
                    session.actions.move(Point(x + step_x * part / 4, y + step_y * part / 4))
                    time.sleep(.05)
                session.actions.release()
                expected = (left + max(step_x, 0), top + max(step_y, 0), width - abs(step_x), height - abs(step_y))
                time.sleep(1)
                found = place(session.read_window())
                print(f"EDGE {name}: {(left, top, width, height)} -> {found}, exact {found == expected}")
                if found == (left, top, width, height) or any(abs(one - other) > LOST for one, other
                        in zip(found, expected)):
                    failed.append(f"{name}: {found}, not {expected}")
        print("\n".join(line for line in self.output().splitlines() if line.startswith("Press")))
        self.assertEqual([], failed, "Edges: an edge did not resize the window")

    # The first click after a drag of the window reaches the page.
    def test_a_click_right_after_a_drag_works(self):
        with self.session() as session:
            self.wait_for_ui(session)
            left, top, width, _ = place(session.read_window())
            session.actions.press(Point(left + width - 161, top + 20))
            for step in range(1, 5):
                session.actions.move(Point(left + width - 161 + 5 * step, top + 20 + 5 * step))
                time.sleep(.05)
            session.actions.release()
            time.sleep(1)
            session.actions.click(self.window_button(session, WindowButton.MAXIMIZE).bounds.center)
            self.wait_for_window(session, "Click: click the maximize button after a drag", "a maximized window",
                lambda window: window.show_state is ShowState.MAXIMIZED)

    def test_the_editing_keys_work(self):
        with self.session() as session:
            self.wait_for_ui(session)
            box, = self.controls(session, Role.TEXT_BOX)
            session.actions.click(box.bounds.center)
            self.wait_for_search_box(session, "click", "with the keys", lambda box: box.focused)
            session.actions.type_text(TYPED)
            self.wait_for_search_box(session, "type", "with the text", lambda box: box.value == TYPED)
            session.actions.press_keys(MODIFIER, "a")
            session.actions.press_keys(MODIFIER, "x")
            self.wait_for_search_box(session, "cut", "without text", lambda box: box.value == "")
            session.actions.press_keys(MODIFIER, "v")
            self.wait_for_search_box(session, "paste", "with the text again", lambda box: box.value == TYPED)

    @unittest.skipUnless(sys.platform == WINDOWS and "NeoHost" in os.environ["DESKTOP_APP"], "only for NeoAstra")
    def test_snap_layouts_of_the_drawn_buttons(self):
        import ctypes
        from ctypes import wintypes
        from windows import win32
        user32 = ctypes.WinDLL("user32")
        user32.WindowFromPoint.argtypes = [wintypes.POINT]
        user32.WindowFromPoint.restype = wintypes.HWND
        user32.SendMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
        os.environ["TRIAL_BUTTONS"] = "system"
        self.addCleanup(os.environ.pop, "TRIAL_BUTTONS")
        with self.session() as session:
            self.wait_for_ui(session)
            left, top, width, _ = place(session.read_window())
            before = {handle for handle in win32.top_level_windows() if win32.is_visible(handle)}
            for x in (width - 60, width - 69, width - 72):
                session.actions.move(Point(left + x, top + 16))
                time.sleep(.2)
            print("SNAP under the pointer: " + win32.describe(win32.window_at(Point(left + width - 69, top + 16))))
            hits = []
            for x in (width - 115, width - 69, width - 23):
                spot = wintypes.POINT(left + x, top + 16)
                under = user32.WindowFromPoint(spot)
                hits.append(user32.SendMessageW(under, WM_NCHITTEST, 0, spot.y << 16 | spot.x))
            print(f"SNAP hit tests of the drawn buttons, from left to right: {hits}")
            time.sleep(3)
            save_screen("snap-hover-system-buttons")
            shown = [win32.describe(handle) for handle in win32.top_level_windows()
                if win32.is_visible(handle) and handle not in before]
            print(f"SNAP LAYOUTS of the drawn buttons, new windows: {shown}")
            self.assertEqual(HIT_BUTTONS, hits, "Snap layouts: Windows is not told of the maximize button")

    # Shows what a start does where WebView2 is missing, through the variables that name an empty folder for it.
    @unittest.skipUnless(sys.platform == WINDOWS, "only Windows needs WebView2 apart")
    def test_start_without_webview2(self):
        from windows import win32
        with tempfile.TemporaryDirectory() as folder:
            environment = {**os.environ, "WEBVIEW2_BROWSER_EXECUTABLE_FOLDER": folder, "TRIAL_RUNTIME": folder}
            before = {handle for handle in win32.top_level_windows() if win32.is_visible(handle)}
            process = subprocess.Popen([str(Path(os.environ["DESKTOP_APP"]).resolve())], env=environment,
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            self.addCleanup(process.kill)
            time.sleep(10)
            save_screen("without-webview2")
            shown = [win32.describe(handle) for handle in win32.top_level_windows()
                if win32.is_visible(handle) and handle not in before]
            print(f"WITHOUT WebView2: exit code {process.poll()}, windows {shown}")
            process.kill()
            print("WITHOUT WebView2: " + process.communicate()[0].decode("utf-8", "replace")[-3000:])


def load_tests(loader, _, __):
    names = [name for name in dir(NeoAstraTests) if name.startswith("test_") and name not in dir(live_trial.TrialTests)]
    return unittest.TestSuite(NeoAstraTests(name) for name in names)


if __name__ == "__main__":
    unittest.main(verbosity=2)
