# Usage: python3 -B -W error .github/checks/platform-tests/mac_dock.py
# Makes the icons of the Dock so small that more icons have room beside them. A full Dock makes all of its icons smaller
# for each further one, so that it gets lower and the free area of the screen higher while an app starts. Begins the
# Dock anew and waits until the free area is higher than before. Fails when that takes longer than DOCK_SECONDS, as on a
# Mac whose Dock has such icons already. clean_mac.py brings the setting back before the next pull request.
import subprocess

from cases.geometry import bottom
from driver.clock import Clock
from driver.synchronizer import wait_until
from macos.visible_area import read_screen_frame, read_visible_area

ICON_SIZE = 24
DOCK_SECONDS = 30


# Sets the size of the icons, and prints the free area before and after.
def main() -> None:
    before = read_visible_area()
    screen = read_screen_frame()
    subprocess.run(["defaults", "write", "com.apple.dock", "tilesize", "-int", str(ICON_SIZE)], check=True)
    subprocess.run(["killall", "Dock"], check=True)
    # While no Dock runs, the free area reaches the lower edge of the screen.
    after = wait_until(Clock(), "make the icons of the Dock smaller", f"more free area above the Dock than {before}",
        read_visible_area, lambda area: area.height > before.height and bottom(area) < bottom(screen), DOCK_SECONDS)
    print(f"The icons of the Dock are {ICON_SIZE} points wide. The free area was {before} and is {after}.")


if __name__ == "__main__":
    main()
