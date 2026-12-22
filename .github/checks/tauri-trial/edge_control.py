# Usage: python3 -B edge_control.py
# Drags the right edge of a plain GTK window without decorations, which asks for the resize at the press, with the
# pointer of Mutter, and prints the size before and after. Tells a fault of Mutter from one of a desktop host.
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "platform-tests"))
sys.path.insert(0, str(Path(__file__).parent))

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from driver.mouse_button import MouseButton
from driver.point import Point
from gi.repository import Gdk, GLib, Gtk
from linux.x_server import XServer
from mutter_drag import MutterInputDevice

window = Gtk.Window()
window.set_decorated(False)
window.set_default_size(600, 400)
window.add_events(Gdk.EventMask.BUTTON_PRESS_MASK)


def press(_, event):
    print("CONTROL press at", event.x_root, event.y_root, flush=True)
    window.begin_resize_drag(Gdk.WindowEdge.EAST, 1, int(event.x_root), int(event.y_root), event.time)
    return True


def drag():
    time.sleep(2)
    print("CONTROL before", window.get_position(), window.get_size(), flush=True)
    device = MutterInputDevice(XServer())
    left, top = window.get_position()
    start = Point(left + 598, top + 200)
    device.move_pointer(start)
    time.sleep(.2)
    device.press_button(MouseButton.LEFT)

    for step in range(1, 5):
        time.sleep(.05)
        device.move_pointer(Point(start.left + 5 * step, start.top))

    time.sleep(.2)
    device.release_button(MouseButton.LEFT)
    time.sleep(1)
    print("CONTROL after", window.get_position(), window.get_size(), flush=True)
    GLib.idle_add(Gtk.main_quit)


window.connect("button-press-event", press)
window.show_all()
threading.Thread(target=drag, daemon=True).start()
Gtk.main()
