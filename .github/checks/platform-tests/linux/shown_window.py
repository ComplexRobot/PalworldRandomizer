from collections.abc import Mapping

from Xlib import X, Xutil
from Xlib.display import Display
from Xlib.xobject.drawable import Window

from driver.rectangle import Rectangle

PROPERTY_BITS = 32


# Shows a white window of the display's connection at the place and size of the area and returns it once the X server
# has it. Each property has its type and its values, of which a text stands for the atom of that name.
def show_window(display: Display, area: Rectangle, properties: Mapping[str, tuple[str, list[int | str]]]) -> Window:
    screen = display.screen()
    left, top, width, height = map(round, (area.left, area.top, area.width, area.height))
    window = screen.root.create_window(left, top, width, height, 0, screen.root_depth, X.InputOutput, X.CopyFromParent,
        background_pixel=screen.white_pixel)
    window.set_wm_normal_hints(flags=Xutil.USPosition | Xutil.USSize)

    for name, (kind, values) in properties.items():
        window.change_property(display.intern_atom(name), display.intern_atom(kind), PROPERTY_BITS,
            [display.intern_atom(value) if isinstance(value, str) else value for value in values])

    window.map()
    display.sync()
    return window
