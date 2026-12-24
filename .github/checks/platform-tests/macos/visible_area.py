import json
import subprocess

from driver.rectangle import Rectangle

LIMIT_SECONDS = 10

# Prints the rectangle of the main screen with the name, measured from the top left corner of that screen.
PROGRAM = """
ObjC.import("AppKit");
const screen = $.NSScreen.screens.objectAtIndex(0);
const area = screen.{name};
const top = screen.frame.size.height - area.origin.y - area.size.height;
JSON.stringify([area.origin.x, top, area.size.width, area.size.height]);
"""


# The area of the main screen that windows may fill now, which changes as the Dock grows and shrinks with its icons.
def read_visible_area() -> Rectangle:
    return _read("visibleFrame")


# The whole main screen, the one with the menu bar.
def read_screen_frame() -> Rectangle:
    return _read("frame")


# The rectangle with the name, read from AppKit by a process of its own. AppKit makes a Python that asks it for the
# screen an app with an icon in the Dock, which macOS may put in front of the tested app, where it takes the keys. It
# never does so with osascript, which has no bundle.
def _read(name: str) -> Rectangle:
    output = subprocess.run(["osascript", "-l", "JavaScript", "-e", PROGRAM.format(name=name)], check=True,
        capture_output=True, text=True, timeout=LIMIT_SECONDS).stdout
    return Rectangle(*json.loads(output))
