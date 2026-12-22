# What the trial needs of each system beside the drivers of platform-tests: the wheel, screenshots, windows of
# browsers, the raw accessibility tree and the memory of an app.
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import psutil

WINDOWS = sys.platform == "win32"
MAC = sys.platform == "darwin"
CHROME_ARGUMENTS = ("--no-first-run", "--no-default-browser-check", "--disable-search-engine-choice-screen",
    "--window-size=1200,760", "--window-position=20,20", "--force-renderer-accessibility")
PROGRAM_FILES = Path("C:/Program Files")
MAC_BROWSERS = {"chrome": "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "firefox": "/Applications/Firefox.app/Contents/MacOS/firefox",
    "edge": "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"}
WINDOWS_BROWSERS = {"chrome": PROGRAM_FILES / "Google/Chrome/Application/chrome.exe",
    "firefox": PROGRAM_FILES / "Mozilla Firefox/firefox.exe",
    "edge": Path("C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe")}
LINUX_BROWSERS = {"chrome": "google-chrome", "firefox": "firefox", "edge": "microsoft-edge"}
FIREFOX_SETTINGS = """user_pref("browser.aboutwelcome.enabled", false);
user_pref("browser.preonboarding.enabled", false);
user_pref("termsofuse.bypassNotification", true);
user_pref("browser.shell.checkDefaultBrowser", false);
user_pref("browser.startup.homepage_override.mstone", "ignore");
user_pref("datareporting.policy.dataSubmissionPolicyBypassNotification", true);
user_pref("browser.translations.enable", false);
"""


# The input device of the system. Input goes to whatever window is under the pointer or has the keys.
def input_device(clock):
    if WINDOWS:
        from windows import win32
        from windows.windows_input_device import WindowsInputDevice
        win32.use_physical_pixels()
        return WindowsInputDevice(clock)

    if MAC:
        from macos.core_foundation import CoreFoundation
        from macos.core_graphics import CoreGraphics
        from macos.quartz_input_device import QuartzInputDevice
        return QuartzInputDevice(CoreGraphics(CoreFoundation()), clock)

    from linux.x_server import XServer
    from linux.xtest_input_device import XTestInputDevice
    return XTestInputDevice(XServer())


# Turns the wheel down by the notches, or up by a negative number.
def turn_wheel(device, notches):
    step = 1 if notches > 0 else -1

    for _ in range(abs(notches)):
        if WINDOWS:
            from windows import win32
            from windows.input_record import InputRecord
            record = InputRecord.mouse(0x0800)
            record.event.mouse.mouseData = -120 * step & 0xFFFFFFFF
            win32.send_input([record])
        elif MAC:
            import ctypes
            library = ctypes.CDLL("/System/Library/Frameworks/CoreGraphics.framework/CoreGraphics")
            library.CGEventCreateScrollWheelEvent.restype = ctypes.c_void_p
            library.CGEventCreateScrollWheelEvent.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32]
            library.CGEventPost.argtypes = [ctypes.c_uint32, ctypes.c_void_p]
            library.CGEventPost(0, library.CGEventCreateScrollWheelEvent(None, 1, 1, ctypes.c_int32(-3 * step)))
        else:
            from Xlib import X
            button = 5 if step > 0 else 4
            device._server.fake_input(X.ButtonPress, button)
            device._server.fake_input(X.ButtonRelease, button)

        yield


# Writes the whole screen to the PNG file.
def take_screenshot(path):
    path.parent.mkdir(parents=True, exist_ok=True)

    if MAC:
        subprocess.run(["screencapture", "-x", str(path)], check=False, timeout=30)
    elif WINDOWS:
        from PIL import ImageGrab
        ImageGrab.grab().save(path)
    else:
        subprocess.run(f'xwd -root -silent | convert xwd:- "png:{path}"', shell=True, check=False, timeout=30)


# The command that opens the address in the browser with a new profile.
def browser_command(name, address):
    profile = Path(tempfile.mkdtemp(prefix=f"trial-{name}-"))

    if name == "safari":
        return ["open", "-W", "-a", "Safari", address]

    executable = str(WINDOWS_BROWSERS[name] if WINDOWS else MAC_BROWSERS[name] if MAC else
        shutil.which(LINUX_BROWSERS[name]))

    if name == "firefox":
        (profile / "user.js").write_text(FIREFOX_SETTINGS, encoding="utf-8")
        waiting = ("-wait-for-browser",) if WINDOWS else ()
        return [executable, *waiting, "-no-remote", "-width", "1200", "-height", "760", "-profile", str(profile),
            address]

    return [executable, f"--user-data-dir={profile}", *CHROME_ARGUMENTS, address]


# The center of the screen in the units of the input device.
def screen_center():
    if WINDOWS:
        from windows import win32
        screen = win32.virtual_screen()
        return screen.width / 2, screen.height / 2

    if MAC:
        import ctypes

        class Rect(ctypes.Structure):
            _fields_ = [(name, ctypes.c_double) for name in ("x", "y", "width", "height")]

        library = ctypes.CDLL("/System/Library/Frameworks/CoreGraphics.framework/CoreGraphics")
        library.CGMainDisplayID.restype = ctypes.c_uint32
        library.CGDisplayBounds.restype = Rect
        library.CGDisplayBounds.argtypes = [ctypes.c_uint32]
        bounds = library.CGDisplayBounds(library.CGMainDisplayID())
        return bounds.width / 2, bounds.height / 2

    return 640, 400


# On Windows, minimizes every other window, such as the console of the runner, and brings the window of one of the
# processes to the foreground.
def bring_to_front(process_ids):
    if WINDOWS:
        from windows import win32

        for handle in win32.top_level_windows():
            if win32.window_process_id(handle) not in process_ids and win32.is_visible(handle) \
                and win32.window_title(handle) not in ("", "Program Manager", "Windows Input Experience"):
                win32.show_window(handle, 6)

        for handle in win32.top_level_windows():
            if win32.window_process_id(handle) in process_ids and win32.is_visible(handle) \
                and win32.window_title(handle) and win32.foreground_window() != handle:
                win32.request_foreground(handle)
                return


# Asks the windows of the processes to close, as a user does, so that the web view saves what it holds.
def ask_to_close(process_ids):
    if WINDOWS:
        from windows import win32

        for handle in win32.top_level_windows():
            if win32.window_process_id(handle) in process_ids and win32.is_visible(handle) \
                and win32.window_title(handle):
                win32.post_close(handle)


# The process with every process below it, and on macOS each web content process that is not in the set before.
def tree_of(process_id, before=frozenset()):
    try:
        root = psutil.Process(process_id)
        found = [root, *root.children(recursive=True)]
    except psutil.NoSuchProcess:
        return []

    if MAC:
        found += [process for process in web_kit_processes() if process.pid not in before]

    return found


# The processes that WebKit runs on macOS outside the tree of the app.
def web_kit_processes():
    return [process for process in psutil.process_iter(["name"])
        if (process.info["name"] or "").startswith("com.apple.WebKit")]


# The memory in megabytes that the processes hold: what each alone uses where the system tells it, else all it uses.
def memory_of(processes):
    total = 0

    for process in processes:
        try:
            total += process.memory_full_info().uss
        except (psutil.AccessDenied, psutil.NoSuchProcess):
            try:
                total += process.memory_info().rss
            except psutil.Error:
                continue

    return round(total / 1e6)


# The lines of the accessibility tree of the app's window as the system reports it, each with its role, name, states.
def accessibility_lines(process_id):
    if WINDOWS:
        import uiautomation
        window = next((child for child in uiautomation.GetRootControl().GetChildren()
            if child.ProcessId == process_id), None)
        return [] if window is None else [_windows_line(control, depth)
            for control, depth in uiautomation.WalkControl(window, includeTop=True, maxDepth=40)]

    if MAC:
        return list(_mac_lines(process_id))

    from linux.accessible_frames import AccessibleFrames
    return list(_linux_lines(AccessibleFrames().only_frame(process_id), 0))


# One line for the control of UI Automation.
def _windows_line(control, depth):
    import uiautomation
    states = [f"aria={control.AriaRole}", control.AriaProperties]

    for pattern, attribute in ((uiautomation.PatternId.TogglePattern, "ToggleState"),
        (uiautomation.PatternId.ExpandCollapsePattern, "ExpandCollapseState"),
        (uiautomation.PatternId.ValuePattern, "Value")):
        found = control.GetPattern(pattern)

        if found:
            states.append(f"{attribute}={str(getattr(found, attribute))[:60]!r}")

    if control.HasKeyboardFocus:
        states.append("focused")

    return f"{'  ' * depth}{control.ControlTypeName} {control.Name[:80]!r} {' '.join(states)}"


# The lines of the accessible of AT-SPI and of those below it.
def _linux_lines(accessible, depth):
    from linux.atspi import Atspi
    from linux.accessible_frames import children
    states = [state.value_nick for state in (Atspi.StateType.FOCUSED, Atspi.StateType.CHECKED,
        Atspi.StateType.INDETERMINATE, Atspi.StateType.EXPANDABLE, Atspi.StateType.EXPANDED,
        Atspi.StateType.SELECTED, Atspi.StateType.INVALID_ENTRY) if accessible.get_state_set().contains(state)]
    attributes = accessible.get_attributes() or {}
    shown = {name: value for name, value in attributes.items()
        if name in ("level", "posinset", "setsize", "live", "haspopup", "keyshortcuts", "valuetext")}
    yield f"{'  ' * depth}{accessible.get_role_name()} {(accessible.get_name() or '')[:80]!r} {states} {shown}"

    for child in children(accessible):
        yield from _linux_lines(child, depth + 1)


# The lines of the accessibility elements of the app on macOS.
def _mac_lines(process_id):
    import ApplicationServices as services
    names = ("AXRole", "AXSubrole", "AXRoleDescription", "AXTitle", "AXDescription", "AXValue", "AXFocused",
        "AXExpanded", "AXDisclosureLevel", "AXSelected")

    def value(element, name):
        error, found = services.AXUIElementCopyAttributeValue(element, name, None)
        return found if error == 0 else None

    def lines(element, depth):
        read = {name: value(element, name) for name in names}
        shown = " ".join(f"{name[2:]}={str(found)[:60]!r}" for name, found in read.items() if found not in (None, ""))
        yield f"{'  ' * depth}{shown}"

        for child in value(element, "AXChildren") or ():
            yield from lines(child, depth + 1)

    yield from lines(services.AXUIElementCreateApplication(process_id), 0)
