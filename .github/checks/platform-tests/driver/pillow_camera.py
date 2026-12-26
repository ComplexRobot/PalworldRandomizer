import re
import subprocess
from pathlib import Path

from PIL import ImageGrab

from driver.driver_error import DriverError
from driver.screen_camera import ScreenCamera

# The characters that stand in a file name as they are. Every run of others becomes one hyphen.
OTHER_CHARACTERS = re.compile(r"[^A-Za-z0-9+]+")


# Takes the pictures with the package Pillow and saves them as PNG files in one folder.
class PillowCamera(ScreenCamera):
    # Saves into the folder, which the first picture creates.
    def __init__(self, folder: Path) -> None:
        self._folder = folder

    # ScreenCamera: a second picture of the same name takes the place of the first.
    def save_picture(self, name: str) -> str:
        path = self._folder / f"{OTHER_CHARACTERS.sub('-', name).strip('-')}.png"

        try:
            self._folder.mkdir(parents=True, exist_ok=True)
            ImageGrab.grab().save(path)
        except (OSError, subprocess.CalledProcessError) as error:
            raise DriverError(f"the picture {path} could not be saved: {error}") from error

        return str(path)
