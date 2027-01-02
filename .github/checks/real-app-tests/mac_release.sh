# Usage: bash .github/checks/real-app-tests/mac_release.sh
# Releases each key and mouse button that a test of the real app left pressed on this Mac, and empties the clipboard.
# The shared Mac tests one pull request after another, and clean_mac.py brings neither back. Fails when a key or a
# button is still down after 5 seconds.
set -euo pipefail
pbcopy < /dev/null
osascript -l JavaScript << 'SCRIPT'
ObjC.import("CoreGraphics");

/** The mouse buttons, each with the event of its release. */
const buttons = [[0, $.kCGEventLeftMouseUp], [1, $.kCGEventRightMouseUp], [2, $.kCGEventOtherMouseUp]];

/** The keys have the numbers below this one. */
const keyCount = 128;

/** How often the script looks whether all are up, and the seconds before each look. */
const mostLooks = 100;
const lookPause = 0.05;

/** The numbers of the keys and the buttons that are down. */
function held() {
    const session = $.kCGEventSourceStateCombinedSessionState;
    const keys = Array.from({ length: keyCount }, (_, key) => key).filter(key => $.CGEventSourceKeyState(session, key));
    return { keys, buttons: buttons.filter(([button]) => $.CGEventSourceButtonState(session, button)) };
}

const place = $.CGEventGetLocation($.CGEventCreate(null));
const first = held();
first.keys.forEach(key => {
    $.CGEventPost($.kCGHIDEventTap, $.CGEventCreateKeyboardEvent(null, key, false));
});
first.buttons.forEach(([button, release]) => {
    $.CGEventPost($.kCGHIDEventTap, $.CGEventCreateMouseEvent(null, release, place, button));
});
let left = held();

for (let looks = 0; looks < mostLooks && left.keys.length + left.buttons.length > 0; looks++) {
    delay(lookPause);
    left = held();
}

if (left.keys.length + left.buttons.length > 0) {
    throw new Error(`Still down are ${JSON.stringify(left)}.`);
}

`Released ${first.keys.length} keys and ${first.buttons.length} mouse buttons.`;
SCRIPT