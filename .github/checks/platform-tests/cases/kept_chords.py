from cases.browser import Browser
from cases.operating_system import OperatingSystem
from cases.target_profile import TargetProfile

# The chords of the cases that each browser on each system keeps for itself, as chord_text writes them. A press of any
# other chord must reach the page. When a browser's update changes what it keeps, its entry changes with it. Each entry
# holds in the state that BrowserLauncher starts the browser in, since Chrome brings back a closed tab of its own only
# when it has one.
KEPT_CHORDS: dict[tuple[Browser | None, OperatingSystem], frozenset[str]] = {
    (Browser.CHROME, OperatingSystem.WINDOWS): frozenset({
        "Control+T", "Control+W", "Control+Shift+T", "Control+Tab", "Control+Shift+Tab"}),
    (Browser.CHROME, OperatingSystem.LINUX): frozenset({
        "Control+T", "Control+W", "Control+Shift+T", "Control+Tab", "Control+Shift+Tab"}),
    (Browser.CHROME, OperatingSystem.MACOS): frozenset({
        "Command+T", "Command+W", "Command+Shift+T", "Shift+Command+]", "Shift+Command+[", "Control+Tab",
        "Control+Shift+Tab"}),
    (Browser.FIREFOX, OperatingSystem.WINDOWS): frozenset({
        "Control+T", "Control+W", "Control+Tab", "Control+Shift+Tab"}),
    (Browser.FIREFOX, OperatingSystem.LINUX): frozenset({
        "Control+T", "Control+W", "Control+Tab", "Control+Shift+Tab"}),
    (Browser.FIREFOX, OperatingSystem.MACOS): frozenset({
        "Command+T", "Command+W", "Control+Tab", "Control+Shift+Tab"}),
    (Browser.SAFARI, OperatingSystem.MACOS): frozenset({
        "Command+T", "Command+W", *(f"Command+{number}" for number in range(1, 10)), "Shift+Command+]",
        "Shift+Command+[", "Control+Tab", "Control+Shift+Tab"}),
}


# The chords that the browser of the target keeps for itself, as chord_text writes them. None in the desktop app.
def kept_chords(profile: TargetProfile) -> frozenset[str]:
    return frozenset() if profile.is_desktop else KEPT_CHORDS[profile.browser, profile.operating_system]
