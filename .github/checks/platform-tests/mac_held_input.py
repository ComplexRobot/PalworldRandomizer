# Usage: python3 -B -W error .github/checks/platform-tests/mac_held_input.py
# Releases each key and mouse button that the driver can press, because a test that was killed on this Mac may have left
# some of them down.
from driver.clock import Clock
from driver.key import Key
from driver.mouse_button import MouseButton
from macos.core_foundation import CoreFoundation
from macos.core_graphics import CoreGraphics
from macos.quartz_input_device import CHARACTER_CODES, QuartzInputDevice


# Releases them all, those that are not down, too, without a pause after each.
def main() -> None:
    device = QuartzInputDevice(CoreGraphics(CoreFoundation()), Clock(), 0)

    for key in (*Key, *CHARACTER_CODES):
        device.release_key(key)

    for button in MouseButton:
        device.release_button(button)


if __name__ == "__main__":
    main()