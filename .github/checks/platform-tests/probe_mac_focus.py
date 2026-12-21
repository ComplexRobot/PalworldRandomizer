# Trial probe for #161, never lands. Usage: APP=<executable> python3 -B probe_mac_focus.py
# Clicks the search box at several points in fresh app sessions and prints, after each step, the search box as the
# driver reads it and the element the app names as AXFocusedUIElement, then the app's output.
import os
import sys
from pathlib import Path

from driver.clock import Clock
from driver.key import Key
from driver.point import Point
from driver.role import Role
from driver.session import Session
from macos.accessibility import Accessibility
from macos.core_foundation import CoreFoundation
from macos.mac_desktop import mac_desktop

EXECUTABLE = Path(os.environ["APP"])
NAMES = ("AXRole", "AXSubrole", "AXPosition", "AXSize", "AXFocused", "AXValue", "AXSelectedTextRange",
    "AXPlaceholderValue")
PAUSE = 2.0


def search_box(session):
    boxes = [control for control in session.read_controls().walk() if control.role is Role.TEXT_BOX]
    return boxes[0] if len(boxes) == 1 else boxes


def report(label, session, desktop, accessibility):
    box = search_box(session)
    print(f"PROBE {label}: box", "none" if isinstance(box, list) else
        f"focused={box.focused} value={box.value!r} caret={box.caret} bounds={box.bounds} "
        f"children={[(c.name, c.bounds) for c in box.children]}", flush=True)

    with desktop.window.focused_element() as element:
        if element is None:
            print(f"PROBE {label}: AXFocusedUIElement none", flush=True)
        else:
            with accessibility.attributes(element, NAMES) as values:
                print(f"PROBE {label}: AXFocusedUIElement {values}", flush=True)

    window = session.read_window()
    print(f"PROBE {label}: window foreground={window.foreground} bounds={window.bounds}", flush=True)


def run(name, steps):
    clock = Clock()
    desktop = mac_desktop(EXECUTABLE, clock)
    accessibility = Accessibility(CoreFoundation())
    print(f"PROBE ===== session {name}", flush=True)

    try:
        with Session(name, desktop.target, clock, sys.stdout) as session:
            session.waits.wait_until("find the search box", "one text box", lambda: search_box(session),
                lambda box: not isinstance(box, list), 20)
            clock.sleep(PAUSE)
            report("start", session, desktop, accessibility)

            for label, act in steps:
                act(session, search_box(session))
                clock.sleep(PAUSE)
                report(label, session, desktop, accessibility)
    except Exception as error:
        print(f"PROBE {name}: raised {type(error).__name__}: {error}", flush=True)

    print(f"PROBE {name}: app output:\n{desktop.process.output()}", flush=True)


def padding(box):
    return Point(box.bounds.center.left, box.bounds.top + 3)


def margin(box):
    inner = min((control.bounds.left for control in box.children), default=box.bounds.left + 8)
    return Point((box.bounds.left + inner) / 2, box.bounds.center.top)


def glyphs(box):
    return Point(box.children[0].bounds.left + 20, box.bounds.center.top) if box.children else box.bounds.center


def main():
    run("center", [
        ("click center", lambda s, b: s.actions.click(b.bounds.center)),
        ("click center again", lambda s, b: s.actions.click(b.bounds.center)),
        ("click top padding", lambda s, b: s.actions.click(padding(b))),
    ])
    run("hover-then-center", [
        ("move to center", lambda s, b: s.actions.move(b.bounds.center)),
        ("click center", lambda s, b: s.actions.click(b.bounds.center)),
    ])
    run("glyphs", [
        ("click placeholder glyphs", lambda s, b: s.actions.click(glyphs(b))),
    ])
    run("margin", [
        ("click margin", lambda s, b: s.actions.click(margin(b))),
        ("type pal", lambda s, b: s.actions.type_text("pal")),
        ("press Left", lambda s, b: s.actions.press_keys(Key.LEFT)),
        ("type x", lambda s, b: s.actions.type_text("x")),
    ])
    run("padding-first", [
        ("click top padding", lambda s, b: s.actions.click(padding(b))),
        ("type pal", lambda s, b: s.actions.type_text("pal")),
    ])
    return 0


if __name__ == "__main__":
    sys.exit(main())
