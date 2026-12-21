# Trial probe for #161, never lands. Usage: python3 -B probe_mac_alert.py <label>, run in .github/checks/platform-tests
# Lists the windows on screen and prints the accessibility tree of each window that the UserNotificationCenter
# process shows, with every element's role, title, value and description.
import sys

from macos.accessibility import Accessibility
from macos.core_foundation import CoreFoundation
from macos.core_graphics import CoreGraphics

NAMES = ("AXRole", "AXSubrole", "AXTitle", "AXValue", "AXDescription", "AXChildren")
OWNERS = ("UserNotificationCenter", "CoreServicesUIAgent", "universalAccessAuthWarn", "SecurityAgent")


def dump(accessibility, element, depth):
    if depth > 8:
        return

    with accessibility.attributes(element, NAMES) as values:
        if values is None:
            return

        print(f"PROBE {'  ' * depth}{values['AXRole']} {values['AXSubrole']} title={values['AXTitle']!r} "
            f"value={values['AXValue']!r} description={values['AXDescription']!r}", flush=True)
        children = values["AXChildren"]

        for child in children if isinstance(children, list) else []:
            dump(accessibility, child, depth + 1)


def main():
    label = sys.argv[1] if len(sys.argv) > 1 else ""
    core = CoreFoundation()
    graphics = CoreGraphics(core)
    accessibility = Accessibility(core)
    windows = graphics.windows_on_screen()
    print(f"PROBE ===== {label}: {len(windows)} windows on screen", flush=True)
    pids = set()

    for window in windows:
        print(f"PROBE window owner={window.get('kCGWindowOwnerName')} pid={window.get('kCGWindowOwnerPID')} "
            f"layer={window.get('kCGWindowLayer')} name={window.get('kCGWindowName')!r} "
            f"bounds={window.get('kCGWindowBounds')}", flush=True)

        if window.get("kCGWindowOwnerName") in OWNERS:
            pids.add(window.get("kCGWindowOwnerPID"))

    for pid in pids:
        print(f"PROBE accessibility tree of pid {pid}:", flush=True)

        try:
            with accessibility.application(pid) as application:
                with accessibility.attributes(application, ("AXWindows",)) as values:
                    for window in (values or {}).get("AXWindows") or []:
                        dump(accessibility, window, 1)
        except Exception as error:
            print(f"PROBE raised {type(error).__name__}: {error}", flush=True)

    return 0


if __name__ == "__main__":
    sys.exit(main())
