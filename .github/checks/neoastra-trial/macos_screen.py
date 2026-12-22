# The size of the main screen of a Mac in points.
import ctypes


# A rectangle of Core Graphics.
class Rectangle(ctypes.Structure):
    _fields_ = [(name, ctypes.c_double) for name in ("left", "top", "width", "height")]


# The width and the height of the main screen.
def points():
    graphics = ctypes.CDLL("/System/Library/Frameworks/CoreGraphics.framework/CoreGraphics")
    graphics.CGDisplayBounds.restype = Rectangle
    graphics.CGDisplayBounds.argtypes = [ctypes.c_uint32]
    bounds = graphics.CGDisplayBounds(graphics.CGMainDisplayID())
    return int(bounds.width), int(bounds.height)
