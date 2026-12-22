# Usage: python compose.py <target> <version> <pages folder> <output folder>
# Types in the search box and in the editor with a dead key, and with an input method that composes Chinese from
# Pinyin where the system has one, and writes compose.json. Fails when a text did not arrive.
import ctypes
import json
import subprocess
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).parents[1] / "platform-tests")]

import systems
from driver.clock import Clock
from driver.key import Key
from trial_page import HOST, Failed, TrialPage

ACCENTED = "\u00e9"
PINYIN = "nihao"
CHINESE = "\u4f60\u597d"
APOSTROPHE_KEY, LETTER_KEY = 48, 26
US_INTERNATIONAL = "00020409"
PINYIN_LAYOUT = "00000804"
MAC_PINYIN = "com.apple.inputmethod.SCIM.ITABC"
MAC_US = "com.apple.keylayout.US"


# Asks the window with the keys on Windows to use the keyboard layout.
def use_windows_layout(name):
    from windows import win32
    user = ctypes.WinDLL("user32", use_last_error=True)
    user.LoadKeyboardLayoutW.restype = ctypes.c_void_p
    layout = user.LoadKeyboardLayoutW(name, 1)
    user.PostMessageW(ctypes.c_void_p(win32.foreground_window()), 0x0050, 0, ctypes.c_void_p(layout))
    return hex(layout or 0)


# Selects the input source on macOS by its id, after enabling it.
def use_mac_source(name):
    script = (f"import Carbon\nlet all = TISCreateInputSourceList([kTISPropertyInputSourceID as String: \"{name}\"] "
        "as CFDictionary, true).takeRetainedValue() as! [TISInputSource]\nprint(all.count)\n"
        "for source in all { print(TISEnableInputSource(source), TISSelectInputSource(source)) }\n")
    return subprocess.run(["swift", "-"], input=script, capture_output=True, text=True, timeout=180)


# The checks of the composed texts.
class Compose:
    def __init__(self, target, version, folder, output):
        self.clock = Clock()
        self.device = systems.input_device(self.clock)
        self.page = TrialPage(target, folder, version, "fresh=1", self.clock, self.device)
        self.output = Path(output) / f"compose-{target}-{version}"
        self.output.mkdir(parents=True, exist_ok=True)
        self.results = {}

    # Presses the dead key for an acute accent and the letter e.
    def dead_key(self):
        if systems.WINDOWS:
            print("layout", use_windows_layout(US_INTERNATIONAL))
            self.clock.sleep(1)
            from windows import win32
            from windows.input_record import InputRecord

            for key in (0xDE, 0x45):
                win32.send_input([InputRecord.keyboard(key, win32.scan_code(key), flags) for flags in (0, 2)])
                self.clock.sleep(0.2)
        elif systems.MAC:
            self.page.press(Key.ALT, "e")
            self.page.press("e")
        else:
            from Xlib import X
            subprocess.run(["setxkbmap", "us", "-variant", "intl"], check=True)
            self.clock.sleep(1)

            for key in (APOSTROPHE_KEY, LETTER_KEY):
                self.device._server.fake_input(X.KeyPress, key)
                self.device._server.fake_input(X.KeyRelease, key)
                self.clock.sleep(0.2)

            subprocess.run(["setxkbmap", "us"], check=True)
            self.clock.sleep(1)

    # Turns the input method for Pinyin on, or off again.
    def use_pinyin(self, on):
        if systems.WINDOWS:
            print("layout", use_windows_layout(PINYIN_LAYOUT if on else "00000409"))
        elif systems.MAC:
            found = use_mac_source(MAC_PINYIN if on else MAC_US)
            print("input source", found.stdout, found.stderr[-300:])
        else:
            found = subprocess.run(["ibus", "engine", "libpinyin" if on else "xkb:us::eng"], capture_output=True,
                text=True)
            print("engine", found.stdout, found.stderr)

        self.clock.sleep(2)

    # Types the Pinyin and takes the first word with Space.
    def pinyin(self):
        self.use_pinyin(True)

        for character in PINYIN:
            self.page.press(character)

        self.clock.sleep(1)
        systems.take_screenshot(self.output / f"composing-{len(self.results)}.png")
        composing = self.page.state()["events"].get("compositionstart", 0)
        self.page.press(" ")
        self.clock.sleep(1)
        self.use_pinyin(False)
        return composing

    # Types with send in the search box or the editor, and waits for the text there.
    def check(self, name, place, send, expected):
        try:
            self.page.click(self.page.state()["controls"]["search"]["place"] if place == "search"
                else self.page.state()["panels"]["editor"])
            detail = send()

            def read(state):
                return state["controls"]["search"]["value"] if place == "search" else state["editor"]["text"]

            self.page.wait(f"{expected!r} in the {place}", lambda state: expected in read(state))
            self.results[name] = {"ok": True, "compositions": detail, "text": read(self.page.state())}
        except Exception as error:
            state = self.page.state()
            self.results[name] = {"ok": False, "detail": repr(error), "search": state["controls"]["search"],
                "editor": state["editor"]["text"], "events": state["events"]}

        systems.take_screenshot(self.output / f"{name.replace(' ', '-')}.png")
        print(name, self.results[name], flush=True)

    # Runs every check.
    def run(self):
        self.page.open()
        self.check("dead key in the search box", "search", self.dead_key, ACCENTED)
        self.check("dead key in the editor", "editor", self.dead_key, ACCENTED)
        self.check("Pinyin in the search box", "search", self.pinyin, CHINESE)
        self.check("Pinyin in the editor", "editor", self.pinyin, CHINESE)
        (self.output / "compose.json").write_text(json.dumps(self.results, indent=1), encoding="utf-8")


# Runs the checks and fails when one failed.
def main():
    compose = Compose(*sys.argv[1:5])

    try:
        compose.run()
    finally:
        compose.page.close()

    failed = [name for name, result in compose.results.items() if not result["ok"]]

    if failed or len(compose.results) != 4:
        raise SystemExit(f"Failed: {failed}")


main()
