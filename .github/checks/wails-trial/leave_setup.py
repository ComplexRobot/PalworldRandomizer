# Clicks through the privacy settings that Windows 11 shows after the first sign-in, whose button Next, later Accept, lies
# at one place, and saves a picture of the screen after it.
import ctypes
import time

from PIL import ImageGrab

for _ in range(8):
    ctypes.windll.user32.SetCursorPos(867, 657)
    ctypes.windll.user32.mouse_event(2, 0, 0, 0, 0)
    ctypes.windll.user32.mouse_event(4, 0, 0, 0, 0)
    time.sleep(3)
time.sleep(10)
ImageGrab.grab().save("pictures/after-setup.png")
