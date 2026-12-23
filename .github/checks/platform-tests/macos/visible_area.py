import json
import subprocess
import sys
from pathlib import Path

from driver.rectangle import Rectangle
from macos.app_kit import AppKit

FOLDER = Path(__file__).resolve().parents[1]


# The area of the main screen that windows may fill now, read by a process of its own. AppKit keeps the area that a
# process without a run loop read first, while the Dock grows and shrinks with the icons in it.
def read_visible_area() -> Rectangle:
    output = subprocess.run([sys.executable, "-B", "-m", "macos.visible_area"], cwd=FOLDER, check=True,
        capture_output=True, text=True, timeout=10).stdout
    return Rectangle(*json.loads(output))


if __name__ == "__main__":
    area = AppKit().visible_area()
    print(json.dumps([area.left, area.top, area.width, area.height]))