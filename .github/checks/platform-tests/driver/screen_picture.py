import math
import subprocess

from PIL import Image, ImageGrab

from driver.driver_error import DriverError
from driver.picture import Picture
from driver.rectangle import Rectangle


# Takes a picture of the whole pixels in the area of the screen with the package Pillow. A screen that draws each point
# with several pixels gives one of them for each point.
def take_picture(area: Rectangle) -> Picture:
    left, top = math.ceil(area.left), math.ceil(area.top)
    right, bottom = math.floor(area.left + area.width), math.floor(area.top + area.height)
    size = (right - left, bottom - top)

    try:
        image = ImageGrab.grab((left, top, right, bottom)).convert("RGB").resize(size, Image.Resampling.NEAREST)
    except (OSError, subprocess.CalledProcessError) as error:
        raise DriverError(f"no picture of {area} could be taken: {error}") from error

    return Picture(Rectangle(left, top, *size), image.tobytes())
