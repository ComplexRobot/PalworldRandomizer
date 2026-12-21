# Trial probe for #161, never lands. Usage: python3 -B .github/checks/platform-tests/probe_windows_caret.py
# Starts the published app and prints, after each step, the search box as the driver reads it, with whether UI
# Automation reports the text pattern on it, then the app's output.
import sys

from driver.clock import Clock
from driver.key import Key
from driver.role import Role
from driver.session import Session
from windows import windows_control_reader as reader
from windows.windows_app_process import WindowsAppProcess
from windows.windows_target import PUBLISHED_EXECUTABLE, windows_target

PAUSE = 2.0
original_control = reader.WindowsControlReader._control


def probe_control(self, element, role):
    if role is Role.TEXT_BOX:
        print("PROBE text box: TextPatternAvailable =", self._flag(element, reader.TEXT_PATTERN_AVAILABLE_PROPERTY),
            "Value =", repr(self._property(element, reader.VALUE_PROPERTY).take_text()), flush=True)

    return original_control(self, element, role)


reader.WindowsControlReader._control = probe_control


def search_box(session):
    boxes = [control for control in session.read_controls().walk() if control.role is Role.TEXT_BOX]
    return boxes[0] if len(boxes) == 1 else boxes


def report(label, session):
    box = search_box(session)
    print(f"PROBE {label}: box", "none" if isinstance(box, list) else
        f"focused={box.focused} value={box.value!r} caret={box.caret} bounds={box.bounds}", flush=True)


def main():
    clock = Clock()
    app = WindowsAppProcess(PUBLISHED_EXECUTABLE, clock)
    target = windows_target(app, clock)

    try:
        with Session("probe", target, clock, sys.stdout) as session:
            session.waits.wait_until("find the search box", "one text box", lambda: search_box(session),
                lambda box: not isinstance(box, list), 20)
            clock.sleep(PAUSE)
            report("start", session)
            box = search_box(session)

            if not box.focused:
                session.actions.click(box.bounds.center)
                clock.sleep(PAUSE)
                report("click center", session)

            session.actions.type_text("pal")
            clock.sleep(PAUSE)
            report("type pal", session)
            session.actions.press_keys(Key.LEFT)
            session.actions.type_text("x")
            clock.sleep(PAUSE)
            report("press Left, type x", session)
    except Exception as error:
        print(f"PROBE raised {type(error).__name__}: {error}", flush=True)

    return 0


if __name__ == "__main__":
    sys.exit(main())
