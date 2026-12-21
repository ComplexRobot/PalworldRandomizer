# Trial probe for #161, never lands. Usage: APP=<executable> python3 -B probe_mac_hit.py
# Lists the windows on screen, asks the accessibility interface which element sits under points of the search box,
# and clicks along the search box's row, printing after each click whether the app logged a press.
import ctypes
import os
import sys
from ctypes import c_float, c_int32, c_void_p
from pathlib import Path

from driver.clock import Clock
from driver.point import Point
from driver.role import Role
from driver.session import Session
from macos.accessibility import Accessibility
from macos.core_foundation import CoreFoundation
from macos.core_graphics import CoreGraphics
from macos.mac_desktop import mac_desktop

EXECUTABLE = Path(os.environ["APP"])
PAUSE = 1.0
AX = ctypes.CDLL("/System/Library/Frameworks/ApplicationServices.framework/ApplicationServices")
AX.AXUIElementCreateSystemWide.restype = c_void_p
AX.AXUIElementCopyElementAtPosition.restype = c_int32
AX.AXUIElementCopyElementAtPosition.argtypes = [c_void_p, c_float, c_float, ctypes.POINTER(c_void_p)]
AX.AXUIElementGetPid.restype = c_int32
AX.AXUIElementGetPid.argtypes = [c_void_p, ctypes.POINTER(c_int32)]
NAMES = ("AXRole", "AXSubrole", "AXPosition", "AXSize", "AXTitle", "AXDescription")


def search_box(session):
    boxes = [control for control in session.read_controls().walk() if control.role is Role.TEXT_BOX]
    return boxes[0] if len(boxes) == 1 else boxes


def element_at(accessibility, point):
    system = AX.AXUIElementCreateSystemWide()
    element = c_void_p()
    error = AX.AXUIElementCopyElementAtPosition(system, point.left, point.top, ctypes.byref(element))

    if error != 0 or not element.value:
        return f"error {error}"

    pid = c_int32()
    AX.AXUIElementGetPid(element.value, ctypes.byref(pid))

    with accessibility.attributes(element.value, NAMES) as values:
        return f"pid {pid.value} {values}"


def presses(desktop):
    return desktop.process.output().count("PROBE press route=Tunnel")


def main():
    clock = Clock()
    desktop = mac_desktop(EXECUTABLE, clock)
    core = CoreFoundation()
    accessibility = Accessibility(core)
    graphics = CoreGraphics(core)

    try:
        with Session("hit", desktop.target, clock, sys.stdout) as session:
            box = session.waits.wait_until("find the search box", "one text box", lambda: search_box(session),
                lambda found: not isinstance(found, list), 20)
            clock.sleep(2.0)
            print(f"PROBE app pid {desktop.process.process_id()} box {box.bounds}", flush=True)

            for window in graphics.windows_on_screen():
                print(f"PROBE window {window}", flush=True)

            row = box.bounds.center.top

            for x in range(170, 870, 50):
                print(f"PROBE element at {x},{row}: {element_at(accessibility, Point(x, row))}", flush=True)

            for x in list(range(200, 870, 50)) + [165]:
                before = presses(desktop)
                session.actions.click(Point(x, row))
                clock.sleep(PAUSE)
                now = search_box(session)
                print(f"PROBE click {x},{row}: app logged {presses(desktop) - before} press(es); box focused="
                    f"{getattr(now, 'focused', None)}", flush=True)
    except Exception as error:
        print(f"PROBE raised {type(error).__name__}: {error}", flush=True)

    print(f"PROBE app output:\n{desktop.process.output()}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
