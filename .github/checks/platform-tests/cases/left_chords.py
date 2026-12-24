from cases.browser import Browser
from cases.operating_system import OperatingSystem
from cases.target_profile import TargetProfile
from driver.key import Key

# The chords that the app leaves to Firefox on a Mac, as chord_text writes them. Firefox passes them to the page and
# goes to another tab of its own, also when the page cancels them.
LEFT_CHORDS = frozenset({"Shift+Command+]", "Shift+Command+["})

# The chord that shows the last tab of Firefox on a Mac, which is the one that its launcher opens the page in.
PAGE_TAB_CHORD = (Key.COMMAND, "9")


# The chords that the app leaves to the browser of the target.
def left_chords(profile: TargetProfile) -> frozenset[str]:
    is_firefox_on_mac = profile.browser == Browser.FIREFOX and profile.operating_system == OperatingSystem.MACOS
    return LEFT_CHORDS if is_firefox_on_mac else frozenset()
