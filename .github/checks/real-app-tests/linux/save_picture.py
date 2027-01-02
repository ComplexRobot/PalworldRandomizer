# Usage: DISPLAY=<screen> /usr/bin/python3 -B save_picture.py <file>, with the package python3-xlib of Ubuntu.
# Saves the windows on the screen of X11 in the PNG file. It draws each window by itself, because the screen of Mutter
# does not show them to other programs of X11.
import struct
import sys
import zlib

from Xlib import X
from Xlib.display import Display

# The bytes of a pixel in the image of a window: blue, green, red and one without a meaning.
PIXEL = 4

# The bytes of a pixel in a PNG file: red, green and blue.
COLORS = 3

# The depths of the windows whose pixels have this form.
DEPTHS = (24, 32)


# Draws the part of the window that lies on the screen of the width and the height into the image of the screen.
def draw(window, image, width, height):
    place = window.get_geometry()
    left, top = max(place.x, 0), max(place.y, 0)
    columns = min(place.x + place.width, width) - left
    rows = min(place.y + place.height, height) - top

    if place.depth not in DEPTHS or columns <= 0 or rows <= 0:
        return

    data = window.get_image(left - place.x, top - place.y, columns, rows, X.ZPixmap, 0xFFFFFFFF).data

    for row in range(rows):
        start = ((top + row) * width + left) * PIXEL
        image[start:start + columns * PIXEL] = data[row * columns * PIXEL:(row + 1) * columns * PIXEL]


# A part of a PNG file.
def chunk(kind, data):
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))


# The PNG file of the image.
def png(image, width, height):
    colors = bytearray(width * height * COLORS)

    for place in range(COLORS):
        colors[place::COLORS] = image[COLORS - 1 - place::PIXEL]

    length = width * COLORS
    lines = b"".join(b"\0" + colors[row * length:(row + 1) * length] for row in range(height))
    return b"".join([b"\x89PNG\r\n\x1a\n", chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)),
        chunk(b"IDAT", zlib.compress(lines)), chunk(b"IEND", b"")])


# Saves the picture of the windows that show, the lowest first, in the file at the path.
def main(path):
    root = Display().screen().root
    size = root.get_geometry()
    image = bytearray(size.width * size.height * PIXEL)

    for window in root.query_tree().children:
        state = window.get_attributes()

        if state.win_class == X.InputOutput and state.map_state == X.IsViewable:
            draw(window, image, size.width, size.height)

    with open(path, "wb") as file:
        file.write(png(image, size.width, size.height))


if __name__ == "__main__":
    main(sys.argv[1])