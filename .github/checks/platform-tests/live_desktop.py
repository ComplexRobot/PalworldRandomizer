# Live tests of the published desktop app through the platform driver of the system they run on. Each starts the app
# that DESKTOP_APP names, waits until its whole UI shows, which is after the splash closed, sends real input and judges
# what the system reports: the window's state and the controls that the accessibility interface lists. On Linux they
# need the session that linux_session.sh starts, on macOS the Accessibility permission.
import faulthandler
import os
import shutil
import sys
import tarfile
import tempfile
import unittest
import urllib.request
from collections.abc import Callable, Iterator
from contextlib import closing, contextmanager
from pathlib import Path
from typing import TYPE_CHECKING
from unittest import mock

from cases.case_context import TAB_WORDS, CaseContext
from cases.entry_kind import EntryKind
from cases.geometry import bottom, right
from cases.locators import Locators
from cases.operating_system import OperatingSystem
from cases.other_window import OtherWindow
from cases.tab_cases import (double_click_on_a_close_button_closes_one_tab, drag_first_tab_after_second,
    dragging_a_tab_reorders_the_tabs, release_over_another_window_ends_the_drag, sweep_over_tabs)
from cases.target_profile import TargetProfile
from cases.window_button import RESTORE, WINDOW_BUTTON_NAMES, WindowButton
from cases.window_cases import strip_leaves_the_window_buttons_clear
from drag_source import ADDRESS, TEXT, DragSource
from driver.app_data import app_data_folder
from driver.clock import Clock
from driver.control import Control
from driver.driver_error import DriverError
from driver.input_actions import InputActions
from driver.key import Key
from driver.point import Point
from driver.rectangle import Rectangle
from driver.role import Role
from driver.session import Session
from driver.show_state import ShowState
from driver.step_failure import StepFailure
from driver.synchronizer import wait_until
from driver.target import Target
from driver.window_state import WindowState

if TYPE_CHECKING:
    from macos.desktop_app import DesktopApp

WINDOWS = "win32"
MAC = "darwin"
TITLE = "Palworld Randomizer"
SPLASH_SHOWN = "Phase SplashShown "
UI_SHOWN = "Phase UIShown "
DOTNET_FOLDER = "DOTNET_ROOT"
APP_ANSWERED = "Phase AppAnswered "
INSTALLED_MARK = "complete.txt"
NOT_INSTALLED = ".NET could not be installed (NoConnection)"

# The libraries of .NET that a test damages: without the first one the launcher cannot start .NET, and with the second
# one empty the program crashes, after which macOS can lay a message over the app.
REMOVED_LIBRARY = "System.Private.CoreLib.dll"
EMPTIED_LIBRARY = "System.Runtime.dll"
DAMAGED_LIBRARIES = [REMOVED_LIBRARY] if sys.platform == MAC else [REMOVED_LIBRARY, EMPTIED_LIBRARY]

# What the error log says about a damaged .NET that the app installed, and about a program that ended on it. A launcher
# that cannot use a .NET is no such end. The entry about the end goes on with the exit code or the signal.
DAMAGED = " is damaged."
PROGRAM_ENDED = "The .NET program of the app "

TRY_AGAIN = "Try again"
OPEN_PAGE = "Open download page"
DOWNLOAD_PAGE = "https://dotnet.microsoft.com/download/dotnet/11.0"

# The archive of a version of .NET for a system, and the name of each system in it.
DOTNET_ARCHIVE = "https://builds.dotnet.microsoft.com/dotnet/Runtime/{0}/dotnet-runtime-{0}-{1}.tar.gz"
DOTNET_SYSTEMS = {WINDOWS: "win-x64", MAC: "osx-arm64"}

# An environment in which each request of the app for the internet fails at once: nothing listens on the port 9.
OFFLINE = {"HTTPS_PROXY": "http://127.0.0.1:9"}
TYPED = "pal"

# The names of the buttons of the New Tab page in their order, a search, and the one page whose name holds it.
PAGES = ["Pal Spawn Randomizer Settings", "Pal Spawn Randomizer Generate", "Pal Spawn Editor", "Settings"]
SEARCH = "edit"
FOUND_PAGE = "Pal Spawn Editor"

# The name of the button that opens the list of the languages, a language in it and its code.
LANGUAGE_BUTTON = "Language"
LANGUAGE = "Deutsch"
LANGUAGE_CODE = '"de"'

# A text that holds no settings, what the app says about it, and the name of the button that closes the message.
DAMAGED_SETTINGS = "{"
DAMAGED_TITLE = "Settings could not be read"
DAMAGED_FILE = "Setup.json could not be read."
DAMAGED_TEXT = f"{DAMAGED_FILE} Its settings start with their default values."
CLOSE_MESSAGE = "Close notification"

# The name of the section with the licenses on the Settings page, and the start of the line of a crate in them.
LICENSES = "Licenses"
LICENSED_CRATE = "\ntauri 2."

# The most characters of a control's line in the message of a failed step.
LISTED_WIDTH = 200

START_SECONDS = 60
INSTALL_SECONDS = 180

# The seconds after which the run counts as stuck. It then ends as failed and prints the line on which it stands.
RUN_SECONDS = 900
WAIT_SECONDS = 10
REOPENED_SECONDS = 3
# Longer than the host waits for the answer of a page before it shows a message.
MINIMIZED_SECONDS = 15

# The width and the height of the started window on a screen with room for them, and the heights at the top and at the
# bottom of the screen that a panel of the desktop takes on Linux, which leaves less.
START_SIZE = (1000, 700)
PANEL_HEIGHTS = (40, 160)

# The starts of the app in which a test tries to minimize the window before the UI shows, and the seconds between two
# looks for the splash.
SPLASH_STARTS = 5
SPLASH_POLL_SECONDS = 0.01

# The seconds for which that window stays minimized. On Linux and macOS its page shows the UI only once the window is
# back, so there it stays so for longer than the host waits for the UI of a page.
SPLASH_MINIMIZED_SECONDS = 1 if sys.platform == WINDOWS else 65

# The show commands of Windows that minimize a window, by itself and from a shortcut set to "Run: Minimized".
MINIMIZE = 6
SHORTCUT_MINIMIZED = 7

# The values with which a taskbar of Linux asks the window manager to minimize a window and to show it again.
ICONIC_STATE = 3
FROM_TASKBAR = 2

MODIFIER = Key.COMMAND if sys.platform == MAC else Key.CONTROL

# What the desktop app of this system is to the shared cases.
SYSTEM = {WINDOWS: OperatingSystem.WINDOWS, MAC: OperatingSystem.MACOS}.get(sys.platform, OperatingSystem.LINUX)
PROFILE = TargetProfile(f"{SYSTEM.value} desktop", SYSTEM, None)

# The names of the buttons at the end of the tab strip in their order, the space between the last one and the room for
# the move area and the window buttons, and how far a measured place may lie from the expected one.
STRIP_END = ["Language", "Settings"]
STRIP_END_SPACE = 8
TOLERANCE = 1

# The distance of a drag in both directions, and the distance from an edge of the window at which one takes hold.
DRAG = 20
EDGE_INSET = 2

# The seconds for which the pointer rests after the press on an edge, as a hand does. On Windows, Tauri counts the way
# of the edge from where the pointer is once the press has reached it, a moment after the press. On Linux, the app hands
# the press to the window manager, and Mutter ignores it once the pointer is 64 pixels away.
EDGE_HOLD = 0 if sys.platform == MAC else 0.05

# The steps of a drag across the screen, the seconds that the pointer rests at its end, where the system shows a
# preview, the distance by which a window gets smaller and then moves up and left for drags in every direction, and the
# rounds of such drags.
LONG_DRAG_STEPS = 15
REST_SECONDS = 1.5
ROOM = 100
UP_AND_LEFT = -60
ROUNDS = 3

# The codes by which a window tells Windows that the pointer is on its maximize button and on the edge at its top.
MAXIMIZE_BUTTON = 9
TOP_EDGE = 12

# The height of the edge at the top of a window that is not maximized, and the pixels by which UI Automation may miss a
# side of a button once the text size or the display scale is not 100 percent, and the first tab on macOS its place in a
# scaled page.
TOP_EDGE_HEIGHT = 4
ROUNDING = 2

# The text sizes of Windows in percent, the last one its default, and the one at which the live tests click.
TEXT_SIZES = (150, 109, 225, 100)
LARGE_TEXT = 150

# The seconds for which a click must not change the window.
UNCHANGED_SECONDS = 1

# The step from the scale of the display that Windows recommends on the hosted machines, 100 percent, to the next one,
# and that scale.
NEXT_SCALE_STEP = 1
NEXT_SCALE = 1.25

# The class of the window of Windows that holds the snap layouts.
SNAP_LAYOUTS_CLASS = "Xaml_WindowedPopupClass"

windows_only = unittest.skipUnless(sys.platform == WINDOWS, "Only Windows has snap layouts.")

# On macOS, the width of the room at the left of the window that the page leaves to the buttons of the system, the
# height of the row of tabs, the width of the move area beside that room, and the most points between the middle of the
# buttons and that of the row.
BUTTON_ROOM = 84
ROW_HEIGHT = 46
MOVE_AREA_WIDTH = 46
LEVEL_ERROR = 1

# How far the first tab lies to the right of that room in a page that is not scaled, and how far below its upper edge a
# test presses, where the title bar of macOS lies over the page.
TAB_DISTANCE = 82
TITLE_BAR_INSET = 4

# The middle of the green button in the title bar that macOS lays over a window in full screen while the pointer is at
# the top of the screen. The accessibility interface does not list that title bar with the window.
FULL_SCREEN_BUTTON = Point(62, 46)

# How far below the top of the maximized window a test presses above a tab. On macOS the press keeps clear of the edge
# that resizes the window.
TOP_INSET = 5 if sys.platform == MAC else 1

# The tabs that a test adds, more than fit side by side at their full width.
MANY_TABS = 8

# On macOS, the size of the window for drags with an exact end, ROOM more than its least width and height, and the least
# distance that such a drag keeps from the menu bar, the Dock and the edges of the screen. The system holds each window
# there for a while.
DRAG_SIZE = (580, 460)
CLEARANCE = 20

# The keys that change the size of the page with the modifier of the system, each with how often a test presses it, once
# more than the page follows, and the scale of the page then.
SCALE_KEYS = [("=", 6, 2.0), ("-", 11, 0.5), ("0", 1, 1.0)]

# The pixels by which a moved window may miss its place. Mutter multiplies the width of the window by the part of it
# that lies left of the press, and drops the fraction of the difference to the place of the pointer.
MOVE_ERROR = 1 if sys.platform == "linux" else 0

# On macOS, the size of the window for a scaled page, in whose first row a tab still fits at the largest scale.
SCALED_SIZE = (900, 460)

# The least width and the least height that the app gives its window, and the property in which X holds them, with their
# place in it.
LEAST_WIDTH = 480
LEAST_HEIGHT = 360
SIZE_HINTS = "WM_NORMAL_HINTS"
LEAST_SIZE = slice(5, 7)

# The letters of the keys that reload, print and search the page in a browser, and the one that a test types then.
BROWSER_KEYS = "rpf"
LETTER = "x"

# What the tests drop on the window beside a file, how far from the corner of the window they start the drag and drop
# it, and the seconds for which the page then stays as it is.
LINK = "https://example.com/"
DROP_INSET = 20
DROPPED_SECONDS = 3

# The points by which macOS misses each side of the half of the screen that it gives to a window.
HALF_ERROR = 1 if sys.platform == MAC else 0


# The driver of the system for the executable.
def target_of(executable: Path, clock: Clock) -> Target:
    if sys.platform == WINDOWS:
        from windows.windows_app_process import WindowsAppProcess
        from windows.windows_target import windows_target
        return windows_target(WindowsAppProcess(executable, clock), clock)

    if sys.platform == MAC:
        from macos.mac_desktop import mac_desktop
        return mac_desktop(executable, clock).target

    from linux.linux_target import linux_target
    from linux.x_server import XServer
    return linux_target(XServer(), executable, clock)


# The area of the screen that the system leaves to windows.
def free_area() -> Rectangle:
    if sys.platform == WINDOWS:
        from windows import win32
        return win32.work_area()

    if sys.platform == MAC:
        from macos.visible_area import read_visible_area
        return read_visible_area()

    from linux.x_server import XServer
    return Rectangle(*XServer().values("_NET_WORKAREA")[:4])


# Unpacks the .NET of the version into the folder, as a user can who installs it by hand.
def unpack_dotnet(version: str, folder: Path) -> None:
    address = DOTNET_ARCHIVE.format(version, DOTNET_SYSTEMS.get(sys.platform, "linux-x64"))

    with urllib.request.urlopen(address) as answer, tarfile.open(fileobj=answer, mode="r|gz") as archive:
        archive.extractall(folder, filter="data")


# The left, top, width and height of the window's place, rounded to whole points.
def place(window: WindowState) -> tuple[int, int, int, int]:
    bounds = window.bounds
    return round(bounds.left), round(bounds.top), round(bounds.width), round(bounds.height)


# Where a drag takes hold on one axis of the window: at its near edge for the side -1, at its far edge for 1 and in the
# middle for 0.
def edge_place(start: int, size: int, side: int) -> float:
    return {-1: start + EDGE_INSET, 0: start + size / 2, 1: start + size - EDGE_INSET - 1}[side]


# The runs of numbers without a gap in the sorted numbers, each as its first and its last one.
def runs(numbers: list[int]) -> list[tuple[int, int]]:
    starts = [number for number in numbers if number - 1 not in numbers]
    ends = [number for number in numbers if number + 1 not in numbers]
    return list(zip(starts, ends, strict=True))


# The desktop app, started once for each test.
class DesktopTests(unittest.TestCase):
    # Builds the target.
    def setUp(self) -> None:
        self.clock = Clock()
        # The scale at which the test has the web view draw the page.
        self.scale = 1.0
        self.target = self.new_target()

    # A driver for one more start of the app.
    def new_target(self) -> Target:
        return target_of(Path(os.environ["DESKTOP_APP"]).resolve(), self.clock)

    # A session of the test on the target that prints its evidence to the output.
    def session(self) -> Session:
        return Session(self.id(), self.target, self.clock, sys.stdout)

    # The session of an app that start starts, without a wait for its window in the foreground.
    @contextmanager
    def session_started_by(self, start: Callable[[], None]) -> Iterator[Session]:
        with mock.patch.object(self.target.app, "start", start), self.session() as session:
            yield session

    # The steps of the shared cases in the session, once the whole UI shows, with the other window, if any.
    def shared_steps(self, session: Session, other_window: OtherWindow | None = None) -> CaseContext:
        self.wait_for_ui(session)
        return CaseContext(session, PROFILE, other_window, None)

    # Waits until the app wrote that its whole UI shows and the accessibility interface lists its search box, which
    # WebKit does only after the first read, and returns the window's state then.
    def wait_for_ui(self, session: Session) -> WindowState:
        session.waits.wait_until("show the UI", f"the line {UI_SHOWN!r} in the app's output",
            lambda: "".join(self.target.app.logs().values()), lambda output: UI_SHOWN in output, START_SECONDS)
        started = self.clock.now()
        self.wait_for_search_box(session, "find the search box", "without text", lambda box: box.value == "")
        print(f"The driver found the search box {self.clock.now() - started:.2f} s after the UI showed.")
        return session.read_window()

    # Waits until accept takes the window's state, and returns it.
    def wait_for_window(self, session: Session, step: str, expected: str,
        accept: Callable[[WindowState], bool]) -> WindowState:
        return session.waits.wait_until(step, expected, session.read_window, accept, WAIT_SECONDS)

    # Waits until the window holds exactly one text box that accept takes, and returns it.
    def wait_for_search_box(self, session: Session, step: str, expected: str,
        accept: Callable[[Control], bool]) -> Control:
        return session.waits.wait_until(step, f"one text box {expected}", lambda: self.controls(session, Role.TEXT_BOX),
            lambda boxes: len(boxes) == 1 and accept(boxes[0]), WAIT_SECONDS)[0]

    # Waits until the window lists a control that accept takes, and returns the first one. A failure names every control
    # that the system lists instead.
    def wait_for_control(self, session: Session, step: str, expected: str,
        accept: Callable[[Control], bool]) -> Control:
        # The controls that accept takes, and a line for each control of the window.
        def read() -> tuple[list[Control], list[str]]:
            root = session.read_controls()
            return [control for control in root.walk() if accept(control)], \
                [line[:LISTED_WIDTH] for line in root.outline(0)]

        accepted, _ = session.waits.wait_until(step, expected, read, lambda state: bool(state[0]), WAIT_SECONDS)
        return accepted[0]

    # The window's controls with the role.
    def controls(self, session: Session, role: Role) -> list[Control]:
        return [control for control in session.read_controls().walk() if control.role is role]

    # The buttons of the New Tab page, in their order, without the settings button above it, which has the name of one.
    def page_buttons(self, session: Session) -> list[Control]:
        row = self.window_button(session, WindowButton.CLOSE).bounds
        return [button for button in self.controls(session, Role.BUTTON) if button.name in PAGES
            and button.bounds.top >= row.top + row.height]

    # Waits until the New Tab page holds the buttons of these names alone, and returns the buttons.
    def wait_for_pages(self, session: Session, step: str, names: list[str]) -> list[Control]:
        return session.waits.wait_until(step, f"the page buttons {names}", lambda: self.page_buttons(session),
            lambda buttons: [button.name for button in buttons] == names, WAIT_SECONDS)

    # The number of tabs in the tab strip.
    def tab_count(self, session: Session) -> int:
        return len(Locators(session.read_controls()).strip().tabs)

    # The window button, found by any of its accessible names.
    def window_button(self, session: Session, button: WindowButton) -> Control:
        return Locators(session.read_controls()).window_button(button)

    # The middle of the move area, which is as wide as a drawn window button and lies beside the minimize button, on the
    # side away from the close button, and on macOS beside the room for the buttons of the system.
    def move_area(self, session: Session) -> Point:
        if sys.platform == MAC:
            window = session.read_window().bounds
            return Point(window.left + BUTTON_ROOM + MOVE_AREA_WIDTH / 2 * self.scale,
                window.top + ROW_HEIGHT / 2 * self.scale)

        minimize = self.window_button(session, WindowButton.MINIMIZE).bounds.center
        maximize = self.window_button(session, WindowButton.MAXIMIZE).bounds.center
        return Point(2 * minimize.left - maximize.left, minimize.top)

    # The button of the language list and the settings button, the last two buttons in the first row of the page beside
    # the window buttons.
    def strip_end(self, session: Session) -> list[Control]:
        top = session.read_window().bounds.top
        buttons = [button for button in self.controls(session, Role.BUTTON) if button.name not in WINDOW_BUTTON_NAMES
            and top < button.bounds.center.top < top + ROW_HEIGHT * self.scale]
        return sorted(buttons, key=lambda button: button.bounds.left)[-2:]

    # The controls with the keys that hold no other control with the keys.
    def focused(self, session: Session) -> list[Control]:
        return [control for control in session.read_controls().walk()
            if control.focused and not any(held.focused for held in list(control.walk())[1:])]

    # Presses the left button at the point, holds it there, moves the pointer by the distances in steps, lets it rest
    # and releases the button.
    def drag_by(self, session: Session, start: Point, right: float, down: float, steps: int = 4, hold: float = 0,
        rest: float = 0) -> None:
        self.drag_with(session.actions, start, right, down, steps, hold, rest)

    # The same drag with the input of the actions.
    def drag_with(self, actions: InputActions, start: Point, right: float, down: float, steps: int, hold: float,
        rest: float) -> None:
        actions.press(start)
        self.clock.sleep(hold)

        for step in range(1, steps + 1):
            actions.move(Point(start.left + right * step / steps, start.top + down * step / steps))
            self.clock.sleep(0.05)

        self.clock.sleep(rest)
        actions.release()

    # The input that also reaches the windows of other programs. The driver of macOS refuses a press on them otherwise.
    def free_actions(self) -> InputActions:
        device = self.target.input_device

        if sys.platform == MAC:
            from macos.core_foundation import CoreFoundation
            from macos.core_graphics import CoreGraphics
            from macos.quartz_input_device import QuartzInputDevice
            device = QuartzInputDevice(CoreGraphics(CoreFoundation()), self.clock)

        return InputActions(device, self.target.window_reader)

    # Drags the value of the kind from the window of another program over the lower left corner of the app's window, and
    # drops it at the point.
    def drop(self, session: Session, kind: str, value: str, end: Point) -> None:
        window = session.read_window().bounds
        corner = Point(window.left + DROP_INSET, bottom(window) - 5 * DROP_INSET)

        with DragSource(kind, value, corner) as source:
            start = source.center
            self.drag_with(self.free_actions(), start, end.left - start.left, end.top - start.top, LONG_DRAG_STEPS,
                0, REST_SECONDS)
            self.clock.sleep(REST_SECONDS)

    # Drags the move area by the distances once the page is laid out for the window, and waits until the window moved by
    # them.
    def check_window_drag(self, session: Session, right: int, down: int) -> None:
        self.wait_for_layout(session)
        self.check_drag(session, "the move area", self.move_area(session), right, down, (right, down, 0, 0))

    # The desktop app of macOS, which alone gets its place from a test and has buttons of the system.
    def mac_app(self) -> "DesktopApp":
        from macos.desktop_app import DesktopApp

        if not isinstance(self.target.app, DesktopApp):
            self.fail(f"The test runs on the desktop app of macOS, not on {self.target.app}.")

        return self.target.app

    # On macOS, puts the window with the size into the middle of the area that the menu bar and the Dock leave free, so
    # that no drag of a test ends where the system holds a window.
    def make_room(self, session: Session, size: tuple[int, int] = DRAG_SIZE) -> None:
        if sys.platform != MAC:
            return

        width, height = size
        center = free_area().center
        goal = (round(center.left - width / 2), round(center.top - height / 2), width, height)
        self.mac_app().place_window(Rectangle(*goal))
        self.wait_for_window(session, "place the window", f"the window at {goal}",
            lambda window: place(window) == goal)
        self.wait_for_layout(session)

    # On macOS, fails the step before its drag when the window comes closer than CLEARANCE to an edge of the free area
    # at one of the two places, each a left, top, width and height.
    def check_room(self, step: str, before: tuple[float, ...], after: tuple[float, ...]) -> None:
        if sys.platform != MAC:
            return

        area = free_area()

        for left, top, width, height in (before, after):
            distance = min(left - area.left, top - area.top, right(area) - left - width, bottom(area) - top - height)

            if distance < CLEARANCE:
                raise StepFailure(step, f"{CLEARANCE} points between the window and the edges of the free area {area}, "
                    "at which macOS holds a window, before and after the drag",
                    f"{distance} points for the window at {(left, top, width, height)}, so no drag started")

    # Drags the move area across the screen to the point.
    def drag_window_to(self, session: Session, end: Point) -> None:
        start = self.move_area(session)
        self.drag_by(session, start, end.left - start.left, end.top - start.top, LONG_DRAG_STEPS,
            rest=REST_SECONDS)

    # Drags the point, on the named part of the window, by the distances, and waits until the window's left, top, width
    # and height changed by those of the change, to within the rounding.
    def check_drag(self, session: Session, part: str, start: Point, right: float, down: float,
        change: tuple[float, float, float, float], hold: float = 0, rounding: int = 0) -> None:
        step = f"drag {part} by {right}, {down}"
        before = place(session.read_window())
        expected = tuple(now + by for now, by in zip(before, change, strict=True))
        self.check_room(step, before, expected)
        self.drag_by(session, start, right, down, hold=hold)
        self.wait_for_window(session, step, f"the window at {expected}, to within {rounding}", lambda window: all(
            abs(now - then) <= rounding for now, then in zip(place(window), expected, strict=True)))

    # Drags the edges on the sides, each -1 for the left or top one, 1 for the right or bottom one and 0 for none, by
    # the distances, and waits until the window changed by them.
    def check_edge_drag(self, session: Session, across: int, down: int, distance: int) -> None:
        left, top, width, height = place(session.read_window())
        start = Point(edge_place(left, width, across), edge_place(top, height, down))
        self.check_drag(session, f"the edges {across}, {down}", start, distance, distance, (distance * (across < 0),
            distance * (down < 0), distance * across, distance * down), EDGE_HOLD)

    # Sets the text size of Windows in percent until the end of the test, also after a failure.
    def set_text_size(self, percent: int) -> None:
        from windows.text_size import set_text_size
        self.addCleanup(set_text_size, set_text_size(percent))

    # Sets the scale of the display, in steps from the one that Windows recommends, until the end of the test, also
    # after a failure.
    def set_display_scale(self, step: int) -> None:
        from windows.display_scale import set_display_scale
        self.addCleanup(set_display_scale, set_display_scale(step))

    # Moves the pointer to the lower half of the window, away from the maximize button, over which Windows 11 shows its
    # snap layouts while the pointer rests there.
    def leave_buttons(self, session: Session) -> None:
        bounds = session.read_window().bounds
        session.actions.move(Point(bounds.center.left, bounds.top + bounds.height * 3 / 4))

    # Waits until the maximize button has the width.
    def wait_for_button_width(self, session: Session, width: float) -> None:
        session.waits.wait_until("change the size of the page", f"a maximize button {width} wide",
            lambda: self.window_button(session, WindowButton.MAXIMIZE).bounds.width,
            lambda found: abs(found - width) <= ROUNDING, WAIT_SECONDS)

    # The pixels in the row and in the column through the middle of the page's maximize button at which Windows finds
    # its maximize button but the page does not draw it, or the other way round, and those at the top at which Windows
    # does not find the edge that resizes a window that is not maximized. Leaves out as many pixels on both sides of
    # each border as the rounding says.
    def wrong_places(self, session: Session, rounding: int) -> dict[str, list[tuple[int, int]]]:
        from windows import win32
        window = session.read_window()
        area, button = window.bounds, self.window_button(session, WindowButton.MAXIMIZE).bounds
        edge = area.top if window.show_state is ShowState.MAXIMIZED else area.top + TOP_EDGE_HEIGHT

        # The places, away from both borders, at which the system finds the code outside of the range or misses it
        # within.
        def wrong(points: dict[int, Point], code: int, start: float, end: float) -> list[tuple[int, int]]:
            return runs([place for place, point in points.items()
                if (win32.hit_test(point) == code) != (start <= place < end)
                and min(abs(place + 0.5 - start), abs(place + 0.5 - end)) > rounding])

        row = {left: Point(left, button.center.top) for left in range(round(area.left), round(right(area)))}
        column = {top: Point(button.center.left, top) for top in range(round(area.top), round(bottom(area)))}
        return {"row": wrong(row, MAXIMIZE_BUTTON, button.left, right(button)),
            "column": wrong(column, MAXIMIZE_BUTTON, edge, bottom(button)),
            "edge": wrong(column, TOP_EDGE, area.top, edge)}

    # Waits until Windows finds its maximize button in the place of the page's one and nowhere else, to within the
    # rounding.
    def wait_for_maximize_place(self, session: Session, step: str, rounding: int = 0) -> None:
        self.leave_buttons(session)
        session.waits.wait_until(step, "Windows to find the maximize button where the page draws it",
            lambda: self.wrong_places(session, rounding), lambda wrong: not any(wrong.values()), WAIT_SECONDS)

    # Clicks the point, and fails when the window changes its place, its size or its state within a second.
    def check_click_keeps_window(self, session: Session, step: str, point: Point) -> None:
        before = session.read_window()
        session.actions.click(point)
        session.waits.hold(step, f"the window {before}", session.read_window, lambda window: window == before,
            UNCHANGED_SECONDS)

    # Clicks the maximize button twice, and checks its place after each click to within the rounding.
    def check_maximize_button(self, session: Session, rounding: int = 0) -> None:
        before = place(session.read_window())
        session.actions.click(self.window_button(session, WindowButton.MAXIMIZE).bounds.center)
        self.wait_for_window(session, "click the maximize button", "a maximized window",
            lambda window: window.show_state is ShowState.MAXIMIZED)
        self.wait_for_layout(session, rounding)
        self.wait_for_maximize_place(session, "maximize the window", rounding)
        session.actions.click(self.window_button(session, WindowButton.MAXIMIZE).bounds.center)
        self.wait_for_window(session, "click the maximize button again", f"a normal window at {before}",
            lambda window: window.show_state is ShowState.NORMAL and place(window) == before)
        self.wait_for_layout(session, rounding)
        self.wait_for_maximize_place(session, "restore the window", rounding)

    # Shows the minimized window again with a click on its button in the taskbar, which also brings it in front of the
    # other windows.
    def show_minimized_window(self, session: Session) -> None:
        from windows.taskbar import taskbar_button
        session.actions.click(taskbar_button(TITLE).bounds.center)
        self.wait_for_window(session, "click the app in the taskbar", "a normal window with the keys",
            lambda window: window.show_state is ShowState.NORMAL and window.foreground)

    # The started app shows one window with the app's title in the foreground, neither maximized nor minimized.
    def test_the_started_window_is_titled_and_in_the_foreground(self) -> None:
        with self.session() as session:
            window = self.wait_for_ui(session)
            self.assertEqual((TITLE, True, True, ShowState.NORMAL),
                (window.title, window.visible, window.foreground, window.show_state))

    # Makes the area of the screen that the system leaves to windows too low for the height of the app, until the end of
    # the test: on Windows with a larger scale, which it returns, and on Linux with a panel. The screen of the hosted
    # Macs is too low as it is.
    def shrink_free_area(self) -> float:
        before = free_area()

        if sys.platform == MAC:
            return 1

        if sys.platform == WINDOWS:
            self.set_display_scale(NEXT_SCALE_STEP)
        else:
            from linux.panel import Panel
            self.addCleanup(Panel(*PANEL_HEIGHTS).close)

        wait_until(self.clock, "shrink the free area", f"another area than {before}", free_area,
            lambda area: area != before, WAIT_SECONDS, lambda: None)
        self.clock.sleep(REST_SECONDS)
        return NEXT_SCALE if sys.platform == WINDOWS else 1

    # Checks that the started window has its size at the scale, or as much of it as the free area of the screen has room
    # for, and lies in the middle of that area, and that its page fills it.
    def check_start_place(self, session: Session, scale: float = 1) -> None:
        window = self.wait_for_ui(session)
        area = free_area()
        width, height = min(START_SIZE[0] * scale, area.width), min(START_SIZE[1] * scale, area.height)
        expected = (area.center.left - width / 2, area.center.top - height / 2, width, height)

        for name, found, goal in zip(("left", "top", "width", "height"), place(window), expected, strict=True):
            self.assertAlmostEqual(goal, found, delta=TOLERANCE, msg=f"The {name} of {window.bounds} in {area}")

        self.wait_for_layout(session, 0 if scale == 1 else ROUNDING)

    # The window has its full size in the middle of the free area of the screen, as far as that has room.
    def test_the_started_window_lies_in_the_middle_of_the_free_area(self) -> None:
        with self.session() as session:
            self.check_start_place(session)

    # On a screen that is too low for the window, the window fits into what the taskbar, the panel or the Dock leaves.
    def test_the_started_window_fits_a_small_free_area(self) -> None:
        scale = self.shrink_free_area()
        self.assertLess(free_area().height, START_SIZE[1] * scale)

        with self.session() as session:
            self.check_start_place(session, scale)

    # Asks the system to minimize the window, and returns whether it is minimized, which it is not without a window.
    def minimize(self) -> bool:
        try:
            if sys.platform == WINDOWS:
                from windows import win32
                win32.show_window(self.target.app.window_handle(), MINIMIZE)
            elif sys.platform == MAC:
                self.mac_app().minimize()
            else:
                self.ask_window_manager("WM_CHANGE_STATE", ICONIC_STATE)

            return self.target.window_reader.read_window().show_state is ShowState.MINIMIZED
        except (DriverError, StepFailure):
            return False

    # Sends the window manager of Linux the message with the value about the app's window.
    def ask_window_manager(self, message: str, value: int) -> None:
        from linux.app_windows import AppWindows
        from linux.x_server import XServer

        with closing(XServer()) as server:
            server.ask_manager(message, AppWindows(server).only_window(self.target.app.process_id), value)

    # Starts the app and minimizes its window while the splash shows. Starts it again when the UI showed first.
    def start_minimized(self) -> None:
        for _ in range(SPLASH_STARTS):
            self.target.app.launch()
            limit = self.clock.now() + START_SECONDS

            while SPLASH_SHOWN not in self.output() or not self.minimize():
                if self.clock.now() >= limit:
                    raise DriverError(f"no splash could be minimized within {START_SECONDS} seconds")

                self.clock.sleep(SPLASH_POLL_SECONDS)

            if UI_SHOWN not in self.output():
                return

            self.target.app.stop()

        raise DriverError(f"the UI showed before the window was minimized in each of {SPLASH_STARTS} starts")

    # Shows the minimized window again, as a click on the app in the taskbar or the Dock does.
    def restore(self, session: Session) -> None:
        if sys.platform == WINDOWS:
            self.show_minimized_window(session)
            return

        if sys.platform == MAC:
            self.mac_app().restore()
        else:
            self.ask_window_manager("_NET_ACTIVE_WINDOW", FROM_TASKBAR)

        self.wait_for_window(session, "restore the window", "a normal window with the keys",
            lambda window: window.show_state is ShowState.NORMAL and window.foreground)

    # Checks that the app is complete: the window at its place, the page all over it and the keys in the page.
    def check_complete(self, session: Session) -> None:
        self.check_start_place(session)
        tabs = self.tab_count(session)
        session.actions.press_keys(MODIFIER, "t")
        session.waits.wait_until("press the shortcut for a new tab", f"{tabs + 1} tabs",
            lambda: self.tab_count(session), lambda count: count == tabs + 1, WAIT_SECONDS)

    # A window that the user minimizes during the splash comes back complete. The error log then holds neither that the
    # page does not respond nor that Windows refused the keys to the page of a minimized window.
    def test_a_window_minimized_during_the_splash_comes_back_complete(self) -> None:
        with self.session_started_by(self.start_minimized) as session:
            session.waits.hold("minimize the window during the splash", "one minimized window", session.read_window,
                lambda window: window.show_state is ShowState.MINIMIZED, SPLASH_MINIMIZED_SECONDS)
            self.restore(session)
            self.check_complete(session)

    # A shortcut set to "Run: Minimized" starts the app too. Tao, the window library of the host, hides the window first
    # and shows it then, so that the window opens as from any other shortcut.
    @unittest.skipUnless(sys.platform == WINDOWS, "Only shortcuts of Windows hold how the window shows.")
    def test_a_shortcut_that_starts_minimized_opens_the_app(self) -> None:
        with self.session_started_by(lambda: self.target.app.launch(SHORTCUT_MINIMIZED)) as session:
            self.check_complete(session)

    # The first page has the keys right after the start, in its search box.
    def test_typed_text_reaches_the_first_page_without_a_click(self) -> None:
        with self.session() as session:
            self.wait_for_ui(session)
            self.wait_for_search_box(session, "start the app", "with the keys", lambda box: box.focused)
            session.actions.type_text(TYPED)
            self.wait_for_search_box(session, f"type {TYPED!r} without a click", f"holding {TYPED!r}",
                lambda box: box.value == TYPED)

    # The search box is empty at first. A click gives it the keys, typed text reaches it with the caret after the text,
    # and Left moves the caret.
    def test_a_click_typed_text_and_keys_reach_the_search_box(self) -> None:
        with self.session() as session:
            self.wait_for_ui(session)
            box, = self.controls(session, Role.TEXT_BOX)
            session.actions.click(box.bounds.center)
            self.wait_for_search_box(session, "click the search box", "with the keys", lambda box: box.focused)
            session.actions.type_text(TYPED)
            self.wait_for_search_box(session, f"type {TYPED!r}", f"holding {TYPED!r} with the caret after it",
                lambda box: (box.value, box.caret) == (TYPED, len(TYPED)))
            session.actions.press_keys(Key.LEFT)
            self.wait_for_search_box(session, "press Left", "with the caret one character back",
                lambda box: (box.value, box.caret) == (TYPED, len(TYPED) - 1))

    # The New Tab page offers every page of the app. A search keeps the page whose name holds it, and a click on its
    # button opens the page in the same tab, in the place of the New Tab page. The window keeps the title of the app.
    def test_a_page_opens_from_the_new_tab_page(self) -> None:
        with self.session() as session:
            self.wait_for_ui(session)
            self.wait_for_pages(session, "show the New Tab page", PAGES)
            box, = self.controls(session, Role.TEXT_BOX)
            session.actions.click(box.bounds.center)
            self.wait_for_search_box(session, "click the search box", "with the keys", lambda box: box.focused)
            session.actions.type_text(SEARCH)
            button, = self.wait_for_pages(session, f"type {SEARCH!r}", [FOUND_PAGE])
            session.actions.click(button.bounds.center)
            session.waits.wait_until("click the page button", f"one tab named {FOUND_PAGE!r}",
                lambda: [tab.name for tab in self.controls(session, Role.TAB)], lambda names: names == [FOUND_PAGE],
                WAIT_SECONDS)
            self.assertEqual([], self.controls(session, Role.TEXT_BOX))
            self.assertEqual(TITLE, session.read_window().title)

    # The Settings page shows the licenses, those of the crates of the host among them, once the user opens their
    # section.
    def test_the_settings_page_shows_the_licenses(self) -> None:
        with self.session() as session:
            self.wait_for_ui(session)
            _, settings = self.strip_end(session)
            session.actions.click(settings.bounds.center)
            section = self.wait_for_control(session, "click the settings button", f"a section {LICENSES!r}",
                lambda control: control.name == LICENSES)
            session.actions.click(section.bounds.center)
            self.wait_for_control(session, "open the licenses", f"a text box holding {LICENSED_CRATE!r}",
                lambda control: control.role is Role.TEXT_BOX and LICENSED_CRATE in control.value)

    # The system's modifier with T adds a tab, and with W closes it.
    def test_the_shortcuts_add_and_close_a_tab(self) -> None:
        with self.session() as session:
            self.wait_for_ui(session)
            before = self.tab_count(session)
            session.actions.press_keys(MODIFIER, "t")
            session.waits.wait_until("press the shortcut for a new tab", f"{before + 1} tabs",
                lambda: self.tab_count(session), lambda count: count == before + 1, WAIT_SECONDS)
            session.actions.press_keys(MODIFIER, "w")
            session.waits.wait_until("press the shortcut to close a tab", f"{before} tabs",
                lambda: self.tab_count(session), lambda count: count == before, WAIT_SECONDS)

    # A tab that a shortcut shows has the keys at once: a new one in its empty search box, and an earlier one where the
    # user left the caret.
    def test_typed_text_reaches_the_page_that_a_shortcut_shows(self) -> None:
        with self.session() as session:
            self.wait_for_ui(session)
            box, = self.controls(session, Role.TEXT_BOX)
            session.actions.click(box.bounds.center)
            self.wait_for_search_box(session, "click the search box", "with the keys", lambda box: box.focused)
            session.actions.type_text(TYPED)
            session.actions.press_keys(Key.LEFT)
            caret = len(TYPED) - 1
            self.wait_for_search_box(session, "press Left", "with the caret one character back",
                lambda box: (box.value, box.caret) == (TYPED, caret))
            session.actions.press_keys(MODIFIER, "t")
            self.wait_for_search_box(session, "press the shortcut for a new tab", "with the keys and without text",
                lambda box: box.focused and box.value == "")
            session.actions.type_text(SEARCH)
            self.wait_for_search_box(session, f"type {SEARCH!r} without a click", f"holding {SEARCH!r}",
                lambda box: box.value == SEARCH)
            session.actions.press_keys(MODIFIER, "1")
            self.wait_for_search_box(session, "press the shortcut for the first tab",
                f"with the keys, holding {TYPED!r} with the caret one character back",
                lambda box: (box.focused, box.value, box.caret) == (True, TYPED, caret))
            session.actions.type_text(TYPED)
            typed = TYPED[:caret] + TYPED + TYPED[caret:]
            self.wait_for_search_box(session, f"type {TYPED!r} without a click", f"holding {typed!r}",
                lambda box: box.value == typed)

    # A double-click on the X of a tab closes that tab alone and leaves the window as it is.
    def test_a_double_click_on_the_x_of_a_tab_closes_it_alone(self) -> None:
        with self.session() as session:
            steps = self.shared_steps(session)
            before = session.read_window()
            double_click_on_a_close_button_closes_one_tab(steps)
            after = session.read_window()
            self.assertEqual((before.show_state, place(before)), (after.show_state, place(after)))

    # A middle click on the selected tab closes it and pastes nothing into the search box of the page that shows then,
    # although Linux pastes the text marked last on a middle click. The text is marked in the page of the closed tab.
    @unittest.skipIf(sys.platform in (WINDOWS, MAC), "Only Linux pastes on a middle click.")
    def test_a_middle_click_on_the_selected_tab_pastes_nothing(self) -> None:
        with self.session() as session:
            steps = self.shared_steps(session)
            steps.click_plus()
            steps.type_in_search(TYPED)
            session.actions.press_keys(MODIFIER, "a")
            steps.middle_click_tab(1)
            steps.settle("middle-click tab 2", "tab 1 selected, its search box empty", steps.snapshot,
                lambda snapshot: (snapshot.selected_index, snapshot.search_value) == (0, ""))

    # Two clicks right after each other on the X of the last tab and on that of its neighbor close both tabs.
    def test_fast_clicks_on_two_close_buttons_close_two_tabs(self) -> None:
        with self.session() as session:
            steps = self.shared_steps(session)
            steps.prepare_tabs()
            locators = steps.locators()
            points = [locators.close_button(tab).bounds.center for tab in reversed(locators.strip().tabs[1:])]

            for point in points:
                session.actions.click(point)

            steps.settle("click the X of tab 3 and of tab 2", "an Undo item in the place of both tabs", steps.strip,
                lambda strip: strip.kinds == (EntryKind.TAB, EntryKind.UNDO_ITEM, EntryKind.UNDO_ITEM, EntryKind.PLUS))

    # A click at the top edge of the maximized window selects the tab below it.
    def test_the_tabs_reach_the_top_edge_of_the_maximized_window(self) -> None:
        with self.session() as session:
            steps = self.shared_steps(session)
            steps.prepare_tabs()
            self.maximize(session)
            self.wait_for_free_area(session)
            self.wait_for_layout(session)
            tab = steps.strip().tab(0).bounds
            session.actions.click(Point(tab.center.left, session.read_window().bounds.top + TOP_INSET))
            steps.wait_selected("click the top edge above tab 1", 0, TAB_WORDS[0])

    # A drag moves a tab while the button is held, and the tab stays at its new place with its page.
    def test_a_drag_reorders_the_tabs(self) -> None:
        with self.session() as session:
            dragging_a_tab_reorders_the_tabs(self.shared_steps(session))

    # A release outside the window ends the drag of a tab: no later move across the strip moves a tab. The window first
    # moves right and down, so that the screen has a point outside it, where its corner was.
    def test_a_release_outside_the_window_ends_a_tab_drag(self) -> None:
        with self.session() as session:
            steps = self.shared_steps(session)
            self.make_room(session)
            left, top, _, _ = place(session.read_window())
            self.check_window_drag(session, DRAG, DRAG)
            steps.prepare_tabs()
            steps.click_tab(0)
            drag_first_tab_after_second(steps)
            session.actions.move(Point(left + DRAG / 2, top + DRAG / 2))
            session.actions.release()
            sweep_over_tabs(steps)

    # A release over another app's window ends the drag of a tab. Only the driver for Windows opens such a window.
    @unittest.skipUnless(sys.platform == WINDOWS, "The driver of this system opens no window of another app.")
    def test_a_release_over_another_window_ends_a_tab_drag(self) -> None:
        from windows.windows_other_window import WindowsOtherWindow

        with self.session() as session:
            release_over_another_window_ends_the_drag(self.shared_steps(session, WindowsOtherWindow()))

    # Tabs that do not fit wrap onto a second row, and none covers a window button.
    def test_wrapped_tabs_leave_the_window_buttons_clear(self) -> None:
        with self.session() as session:
            strip_leaves_the_window_buttons_clear(self.shared_steps(session))

    # The language button and the settings button lie in the first row in this order, right of the plus. They end at the
    # room for the move area and the window buttons. On macOS, whose window buttons are at the left, they end at the
    # right edge of the window.
    def test_the_first_row_ends_with_the_language_and_the_settings_button(self) -> None:
        with self.session() as session:
            window = self.wait_for_ui(session).bounds
            plus = Locators(session.read_controls()).strip().plus.bounds
            minimize = self.window_button(session, WindowButton.MINIMIZE).bounds
            buttons = self.strip_end(session)
            language, settings = (button.bounds for button in buttons)
            room = right(window) if sys.platform == MAC else minimize.left - minimize.width
            self.assertEqual(STRIP_END, [button.name for button in buttons])
            self.assertLess(right(plus), language.left)
            self.assertLessEqual(right(language), settings.left)
            self.assertAlmostEqual(room - STRIP_END_SPACE, right(settings), delta=TOLERANCE)

            top = window.top if sys.platform == MAC else minimize.top
            end = window.top + ROW_HEIGHT if sys.platform == MAC else bottom(minimize)

            for bounds in (language, settings):
                self.assertGreaterEqual(bounds.top, top)
                self.assertLessEqual(bottom(bounds), end)

    # Shift+Tab in the open language list moves the keys from the first row to the last. The web view's own action
    # would move them out of the list, and the app acts on the key only when the page canceled that action.
    def test_the_page_cancels_a_key_that_the_web_view_acts_on(self) -> None:
        with self.session() as session:
            self.wait_for_ui(session)
            button, _ = self.strip_end(session)
            session.actions.click(button.bounds.center)
            below = button.bounds.top + button.bounds.height
            first, = session.waits.wait_until("open the language list", "one row with the keys below the button",
                lambda: self.focused(session), lambda rows: len(rows) == 1 and rows[0].bounds.top >= below
                    and rows[0].role is not Role.TEXT_BOX, WAIT_SECONDS)
            session.actions.press_keys(Key.SHIFT, Key.TAB)
            session.waits.wait_until("press Shift+Tab", "a row under the first with the keys",
                lambda: self.focused(session), lambda rows: len(rows) == 1 and rows[0].bounds.top > first.bounds.top
                    and rows[0].bounds.left == first.bounds.left, WAIT_SECONDS)

    # The keys with which a browser reloads, prints and searches a page do nothing: the tabs stay, and the search box
    # still has the keys and takes the next letter.
    def test_the_keys_of_the_web_view_do_nothing(self) -> None:
        with self.session() as session:
            self.wait_for_ui(session)
            session.actions.press_keys(MODIFIER, "t")
            session.waits.wait_until("press the shortcut for a new tab", "2 tabs", lambda: self.tab_count(session),
                lambda count: count == 2, WAIT_SECONDS)
            box, = self.controls(session, Role.TEXT_BOX)
            session.actions.click(box.bounds.center)
            self.wait_for_search_box(session, "click the search box", "with the keys", lambda box: box.focused)

            for key in BROWSER_KEYS:
                session.actions.press_keys(MODIFIER, key)
                self.clock.sleep(REST_SECONDS)

            session.actions.press_keys(LETTER)
            self.wait_for_search_box(session, f"press the keys {BROWSER_KEYS!r} and then {LETTER!r}",
                f"holding {LETTER!r}", lambda box: box.value == LETTER)
            self.assertEqual(2, self.tab_count(session))

    # A file, a link and a text that the user drops on the page change nothing, nor does a file on the search box. The
    # search box takes a text, which also shows that the drops arrive.
    def test_a_drop_changes_nothing_but_the_text_of_a_text_box(self) -> None:
        with tempfile.TemporaryDirectory() as folder, self.session() as session:
            file = Path(folder).resolve() / "Dropped.html"
            file.write_text("<!DOCTYPE html><title>Dropped</title><p>Dropped</p>")
            self.wait_for_ui(session)
            window = session.read_window().bounds
            page = Point(window.center.left, bottom(window) - 3 * DROP_INSET)
            box = self.controls(session, Role.TEXT_BOX)[0].bounds.center

            for kind, value, end in ((ADDRESS, file.as_uri(), page), (ADDRESS, file.as_uri(), box),
                (ADDRESS, LINK, page), (TEXT, LINK, page)):
                self.drop(session, kind, value, end)
                session.waits.hold(f"drop {value} at {end}", "one tab and an empty search box",
                    lambda: (self.tab_count(session), [found.value for found in self.controls(session, Role.TEXT_BOX)]),
                    lambda state: state == (1, [""]), DROPPED_SECONDS)

            self.drop(session, TEXT, TYPED, box)
            self.wait_for_search_box(session, f"drop {TYPED!r} on the search box", f"holding {TYPED!r}",
                lambda box: box.value == TYPED)

    # Presses the key with the modifier of the system as often as told, and waits until the page has the scale, at which
    # the plus, whose width in a page that is not scaled is given, is as much wider.
    def scale_page(self, session: Session, key: str, presses: int, scale: float, width: float) -> None:
        for _ in range(presses):
            session.actions.press_keys(MODIFIER, key)

        self.scale = scale
        session.waits.wait_until(f"press {key!r} {presses} times", f"a plus {width * scale} wide",
            lambda: Locators(session.read_controls()).strip().plus.bounds.width,
            lambda found: abs(found - width * scale) <= ROUNDING, WAIT_SECONDS)

    # Checks that the strip of a scaled page still works: no tab lies under a window button, the plus adds a tab, the
    # move area moves the window there and back, and the window is maximized and restored.
    def check_scaled_strip(self, session: Session) -> None:
        self.wait_for_layout(session, ROUNDING)
        strip = Locators(session.read_controls())
        self.assertEqual([], strip.window_button_overlaps())
        tabs = self.tab_count(session)
        session.actions.click(strip.strip().plus.bounds.center)
        session.waits.wait_until("click the plus", f"{tabs + 1} tabs", lambda: self.tab_count(session),
            lambda count: count == tabs + 1, WAIT_SECONDS)

        for distance in (DRAG, -DRAG):
            self.check_drag(session, "the move area", self.move_area(session), distance, distance,
                (distance, distance, 0, 0), rounding=MOVE_ERROR)

        if sys.platform == WINDOWS:
            self.wait_for_maximize_place(session, "scale the page", ROUNDING)

        before = place(session.read_window())
        self.maximize(session)
        self.wait_for_free_area(session)
        self.wait_for_layout(session, ROUNDING)
        self.toggle_maximized(session)
        self.wait_for_window(session, "restore the window", f"a normal window at {before}",
            lambda window: window.show_state is ShowState.NORMAL and place(window) == before)

    # The keys that enlarge and shrink a page in a browser do so between half and double the size, and the strip works
    # at both ends, with more tabs than fit side by side.
    def test_the_keys_enlarge_and_shrink_the_page(self) -> None:
        with self.session() as session:
            self.wait_for_ui(session)
            self.make_room(session, SCALED_SIZE)
            width = Locators(session.read_controls()).strip().plus.bounds.width

            for _ in range(MANY_TABS):
                session.actions.press_keys(MODIFIER, "t")

            for key, presses, scale in SCALE_KEYS:
                self.scale_page(session, key, presses, scale, width)
                self.check_scaled_strip(session)

    # How far the language button and the settings button keep from the ends of the place that the window buttons and
    # the move area leave them.
    def strip_end_room(self, session: Session) -> tuple[float, float]:
        window = session.read_window().bounds
        language, settings = (button.bounds for button in self.strip_end(session))

        if sys.platform == MAC:
            start, end = window.left + BUTTON_ROOM + MOVE_AREA_WIDTH * self.scale, right(window)
        else:
            minimize = self.window_button(session, WindowButton.MINIMIZE).bounds
            start, end = window.left, minimize.left - minimize.width

        return language.left - start, end - right(settings)

    # The window has its least size as soon as it shows, while its page still loads.
    @unittest.skipUnless(SYSTEM is OperatingSystem.LINUX, "Only X tells another program the least size of a window.")
    def test_the_window_has_its_least_size_from_its_first_moment(self) -> None:
        from linux.app_windows import AppWindows
        from linux.x_server import XServer

        with closing(XServer()) as server, self.session_started_by(self.target.app.launch) as session:
            windows = AppWindows(server)
            process_id = self.target.app.process_id
            session.waits.wait_until("show the window", "one window of the app", lambda: windows.shows_one(process_id),
                bool, START_SECONDS)
            hints = server.values(SIZE_HINTS, windows.only_window(process_id))
            self.assertEqual((LEAST_WIDTH, LEAST_HEIGHT), hints[LEAST_SIZE])

    # In a window of the least width, the first row of a page of the largest scale still holds the language button, the
    # settings button, the move area and the window buttons side by side.
    def test_the_first_row_of_the_largest_page_fits_the_least_window(self) -> None:
        with self.session() as session:
            self.wait_for_ui(session)
            self.make_room(session, SCALED_SIZE)
            key, presses, scale = SCALE_KEYS[0]
            width = Locators(session.read_controls()).strip().plus.bounds.width
            self.scale_page(session, key, presses, scale, width)
            window = session.read_window().bounds
            edge = Point(edge_place(round(window.left), round(window.width), 1), window.center.top)
            change = LEAST_WIDTH - round(window.width)
            self.check_drag(session, "the right edge to the least width", edge, change, 0, (0, 0, change, 0), EDGE_HOLD)
            session.waits.wait_until("narrow the window", "the end of the strip beside the window buttons",
                lambda: self.strip_end_room(session), lambda room: min(room) >= -ROUNDING, WAIT_SECONDS)
            self.assertEqual([], Locators(session.read_controls()).window_button_overlaps())

    # A click on the maximize button maximizes the window, and a second click restores its place and size.
    @unittest.skipIf(sys.platform == MAC, "The button of macOS enters full screen, which has a test of its own.")
    def test_the_maximize_button_maximizes_and_restores_the_window(self) -> None:
        with self.session() as session:
            before = self.wait_for_ui(session)
            session.actions.click(self.window_button(session, WindowButton.MAXIMIZE).bounds.center)
            self.wait_for_window(session, "click the maximize button", "a maximized window",
                lambda window: window.show_state is ShowState.MAXIMIZED)
            self.wait_for_free_area(session)
            self.wait_for_layout(session)
            session.actions.click(self.window_button(session, WindowButton.MAXIMIZE).bounds.center)
            self.wait_for_window(session, "click the maximize button again", f"a normal window at {place(before)}",
                lambda window: window.show_state is ShowState.NORMAL and place(window) == place(before))

    # A double-click on empty space of the strip maximizes the window, and a second one restores its place and size.
    def test_a_double_click_on_the_strip_maximizes_and_restores_the_window(self) -> None:
        with self.session() as session:
            before = self.wait_for_ui(session)
            session.actions.click(Locators(session.read_controls()).empty_strip_point(), count=2)
            self.wait_for_window(session, "double-click the strip", "a maximized window",
                lambda window: window.show_state is ShowState.MAXIMIZED)
            self.wait_for_layout(session)
            session.actions.click(Locators(session.read_controls()).empty_strip_point(), count=2)
            self.wait_for_window(session, "double-click the strip again", f"a normal window at {place(before)}",
                lambda window: window.show_state is ShowState.NORMAL and place(window) == place(before))

    # Waits until the maximize button has exactly the name.
    def wait_for_maximize_name(self, session: Session, step: str, name: str) -> None:
        session.waits.wait_until(step, f"a maximize button with the name {name!r}",
            lambda: self.window_button(session, WindowButton.MAXIMIZE).name, lambda found: found == name, WAIT_SECONDS)

    # The maximize button has the name Restore while the window is maximized and the name Maximize otherwise, whether a
    # click on it or a double-click on the strip changed the window.
    @unittest.skipIf(sys.platform == MAC, "The system draws and names the buttons of macOS.")
    def test_the_maximize_button_has_the_name_restore_in_a_maximized_window(self) -> None:
        with self.session() as session:
            before = place(self.wait_for_ui(session))
            self.wait_for_maximize_name(session, "start the app", WindowButton.MAXIMIZE.value)
            self.maximize(session)
            self.wait_for_maximize_name(session, "click the maximize button", RESTORE)
            self.wait_for_free_area(session)
            self.wait_for_layout(session)
            session.actions.click(Locators(session.read_controls()).empty_strip_point(), count=2)
            self.wait_for_maximize_name(session, "double-click the strip", WindowButton.MAXIMIZE.value)
            self.wait_for_window(session, "double-click the strip", f"a normal window at {before}",
                lambda window: window.show_state is ShowState.NORMAL and place(window) == before)
            self.wait_for_layout(session)
            session.actions.click(Locators(session.read_controls()).empty_strip_point(), count=2)
            self.wait_for_maximize_name(session, "double-click the strip again", RESTORE)
            self.wait_for_free_area(session)
            self.wait_for_layout(session)
            self.toggle_maximized(session)
            self.wait_for_maximize_name(session, "click the maximize button again", WindowButton.MAXIMIZE.value)

    # Waits until the page is laid out for the size of the window: the close button is at the upper right corner, to
    # within the pixels by which its place may be rounded. On macOS, where all that a test takes hold of lies at the
    # left, the first tab is beside the room for the buttons, to within those pixels in a scaled page and exactly in
    # another one. Some versions of WebKit keep text at 9 points or more in a page that is made smaller, and the app
    # icon before the tab grows with the text.
    def wait_for_layout(self, session: Session, rounding: int = 0) -> None:
        # How far the close button is from the right side of the window.
        def side_distance() -> float:
            window = session.read_window().bounds
            button = self.window_button(session, WindowButton.CLOSE).bounds
            return window.left + window.width - button.left - button.width

        if sys.platform == MAC:
            self.wait_for_tabs(session, "lay out the page", BUTTON_ROOM, 0 if self.scale == 1 else rounding)
            return

        session.waits.wait_until("lay out the page", "the close button at the side of the window", side_distance,
            lambda distance: abs(distance) <= rounding, WAIT_SECONDS)

    # Waits until the first tab lies beside a room of the width at the left of the window, to within the rounding.
    def wait_for_tabs(self, session: Session, step: str, room: float, rounding: int = 0) -> None:
        expected = room + TAB_DISTANCE * self.scale
        session.waits.wait_until(step, f"the first tab {expected} points into the window",
            lambda: self.controls(session, Role.TAB)[0].bounds.left - session.read_window().bounds.left,
            lambda distance: abs(round(distance) - expected) <= rounding, WAIT_SECONDS)

    # Clicks the maximize button, or on macOS, where that button enters full screen, double-clicks the move area.
    def toggle_maximized(self, session: Session) -> None:
        if sys.platform == MAC:
            session.actions.click(self.move_area(session), count=2)
        else:
            session.actions.click(self.window_button(session, WindowButton.MAXIMIZE).bounds.center)

    # Maximizes the window and returns its state then.
    def maximize(self, session: Session) -> WindowState:
        self.toggle_maximized(session)
        return self.wait_for_window(session, "maximize the window", "a maximized window",
            lambda window: window.show_state is ShowState.MAXIMIZED)

    # On Windows, waits until the maximized window fills all but the taskbar, once the system ended its animation.
    def wait_for_free_area(self, session: Session) -> None:
        if sys.platform == WINDOWS:
            area = free_area()
            self.wait_for_window(session, "maximize the window", f"the window at {area}",
                lambda window: window.bounds == area)

    # A click on the minimize button minimizes the window and takes the keys from it. Its page still answers the host
    # then, so that no message shows, which would be a second window.
    def test_the_minimize_button_minimizes_the_window(self) -> None:
        with self.session() as session:
            self.wait_for_ui(session)
            session.actions.click(self.window_button(session, WindowButton.MINIMIZE).bounds.center)
            self.wait_for_window(session, "click the minimize button", "a minimized window without the keys",
                lambda window: window.show_state is ShowState.MINIMIZED and not window.foreground)
            session.waits.hold("leave the window minimized", "one minimized window", session.read_window,
                lambda window: window.show_state is ShowState.MINIMIZED, MINIMIZED_SECONDS)

    # A drag of the move area moves the window by the distance of the drag and keeps its size.
    def test_a_drag_of_the_move_area_moves_the_window(self) -> None:
        with self.session() as session:
            self.wait_for_ui(session)
            self.make_room(session)
            self.check_window_drag(session, DRAG, DRAG)

    # A drag of an edge resizes the window: of the top left corner, and on macOS of the right edge.
    def test_a_drag_of_an_edge_resizes_the_window(self) -> None:
        with self.session() as session:
            self.wait_for_ui(session)
            self.make_room(session)

            if sys.platform == MAC:
                self.check_edge_drag(session, 1, 0, -DRAG)
            else:
                self.check_edge_drag(session, -1, -1, DRAG)

    # Repeated drags of the move area and of each edge and corner move and resize the window by their exact distance,
    # back and forth. On macOS the only edge is the right one.
    def test_repeated_drags_move_and_resize_the_window_exactly(self) -> None:
        with self.session() as session:
            self.wait_for_ui(session)

            if sys.platform == MAC:
                sides = [(1, 0)]
                self.make_room(session)
            else:
                sides = [(across, down) for across in (-1, 0, 1) for down in (-1, 0, 1) if across or down]
                self.check_edge_drag(session, -1, -1, ROOM)
                self.check_window_drag(session, UP_AND_LEFT, UP_AND_LEFT)

            for _ in range(ROUNDS):
                for distance in (DRAG, -DRAG):
                    self.check_window_drag(session, distance, distance)

                for across, down in sides:
                    self.check_edge_drag(session, across, down, DRAG)
                    self.check_edge_drag(session, across, down, -DRAG)

    # On macOS, a drag of the bottom right corner resizes the window by its exact distance in both directions. There, a
    # press on the bottom edge between the corners moves each window with a title bar.
    @unittest.skipUnless(sys.platform == MAC, "The repeated drags take hold of each corner on the other systems.")
    def test_drags_of_the_bottom_right_corner_resize_the_window_exactly(self) -> None:
        with self.session() as session:
            self.wait_for_ui(session)
            self.make_room(session)

            for _ in range(ROUNDS):
                for distance in (DRAG, -DRAG):
                    self.check_edge_drag(session, 1, 1, distance)

    # The window fills the left half of the screen after a drag to its left edge, as each window of the system does, and
    # has its size back after a drag away from there.
    def test_a_drag_to_the_left_edge_fills_the_left_half(self) -> None:
        with self.session() as session:
            before = place(self.wait_for_ui(session))
            area = free_area()

            # The place of the window and the left half of the free area, both as they are now.
            def read_places() -> tuple[tuple[float, ...], tuple[float, ...]]:
                free = free_area()
                return place(session.read_window()), (free.left, free.top, free.width // 2, free.height)

            self.drag_window_to(session, Point(area.left, area.center.top))
            session.waits.wait_until("drag to the left edge", "the window at the left half of the free area",
                read_places, lambda places: all(abs(now - goal) <= HALF_ERROR
                    for now, goal in zip(places[0], places[1], strict=True)), WAIT_SECONDS)
            self.wait_for_layout(session)
            self.drag_window_to(session, area.center)
            self.wait_for_window(session, "drag away from the edge", f"a window of the size {before[2:]}",
                lambda window: place(window)[2:] == before[2:])

    # A drag of the maximized window moves it along with the pointer and gives it its size back. On macOS it keeps the
    # size of the maximized window, as each window of the system does.
    def test_a_drag_from_the_maximized_state_restores_the_window(self) -> None:
        with self.session() as session:
            before = self.wait_for_ui(session)
            maximized = self.maximize(session)
            self.wait_for_layout(session)
            size = place(session.read_window() if sys.platform == MAC else before)[2:]
            end = maximized.bounds.center
            self.drag_window_to(session, end)
            restored = self.wait_for_window(session, "drag the maximized window", f"a window of the size {size}",
                lambda window: window.show_state is ShowState.NORMAL and place(window)[2:] == size)
            self.assertTrue(restored.bounds.left <= end.left <= restored.bounds.left + restored.bounds.width,
                f"The window at {place(restored)} is not at the pointer at {end}.")

    # A double click on the move area maximizes the window, and a second one restores its place and size.
    def test_a_double_click_on_the_move_area_maximizes_and_restores_the_window(self) -> None:
        with self.session() as session:
            before = place(self.wait_for_ui(session))
            session.actions.click(self.move_area(session), count=2)
            self.wait_for_window(session, "double-click the move area", "a maximized window",
                lambda window: window.show_state is ShowState.MAXIMIZED)
            self.wait_for_layout(session)
            session.actions.click(self.move_area(session), count=2)
            self.wait_for_window(session, "double-click the move area again", f"a normal window at {before}",
                lambda window: window.show_state is ShowState.NORMAL and place(window) == before)

    # The green button of macOS gives the window the whole screen, where the system hides the buttons and the tabs take
    # their room. The pointer at the top of the screen shows them again, and the green one then ends the full screen,
    # which gives the window its place and the buttons their room back. The mouse sizes the window before, away from the
    # Dock: macOS brings back the size from the mouse, and not one from the accessibility interface, and cuts a window
    # that reaches the Dock anew.
    @unittest.skipUnless(sys.platform == MAC, "Only macOS has a button for full screen.")
    def test_the_green_button_enters_and_leaves_full_screen(self) -> None:
        from macos.app_kit import AppKit
        screen = AppKit().screen_frame()

        with self.session() as session:
            self.wait_for_ui(session)
            self.make_room(session)
            self.check_edge_drag(session, 1, 1, DRAG)
            before = place(session.read_window())
            session.actions.click(self.window_button(session, WindowButton.MAXIMIZE).bounds.center)
            self.wait_for_window(session, "click the green button", f"the window at {screen}",
                lambda window: window.bounds == screen)
            self.wait_for_tabs(session, "enter full screen", 0)
            self.show_title_bar(session, Point(screen.center.left, 0))
            session.actions.click(FULL_SCREEN_BUTTON)
            self.wait_for_window(session, "click the green button again", f"the window at {before}",
                lambda window: place(window) == before)
            self.wait_for_tabs(session, "leave full screen", BUTTON_ROOM)
            self.check_system_buttons(session)

    # Moves the pointer to the point at the top of the screen, again and again as a hand does, until the green button of
    # a window in full screen lies where a click reaches it. macOS does not show the title bar after each single move.
    def show_title_bar(self, session: Session, top: Point) -> None:
        # Moves the pointer, and returns whether the green button is in its place.
        def is_shown() -> bool:
            session.actions.move(top)
            return self.mac_app().has_green_button_at(FULL_SCREEN_BUTTON)

        session.waits.wait_until("show the title bar", f"the green button at {FULL_SCREEN_BUTTON}", is_shown, bool,
            WAIT_SECONDS)

    # Checks that the buttons of the system lie in the room that the page leaves them, level with the row of tabs, and
    # that no tab, button or text box lies under them.
    def check_system_buttons(self, session: Session) -> None:
        self.wait_for_layout(session)
        window = session.read_window().bounds
        locators = Locators(session.read_controls())
        buttons = [locators.window_button(button).bounds for button in WindowButton]
        self.assertGreater(min(button.left for button in buttons), window.left)
        self.assertLess(max(button.left + button.width for button in buttons), window.left + BUTTON_ROOM)
        self.assertGreater(min(button.top for button in buttons), window.top)
        self.assertLess(max(button.top + button.height for button in buttons), window.top + ROW_HEIGHT)

        for button in buttons:
            self.assertAlmostEqual(window.top + ROW_HEIGHT / 2, button.center.top, delta=LEVEL_ERROR)

        self.assertEqual([], locators.window_button_overlaps())

    # The buttons of macOS keep their place and nothing lies under them: in the started window, in the maximized one,
    # and with many tabs in one of the least width.
    @unittest.skipUnless(sys.platform == MAC, "Only macOS shows its own buttons over the page.")
    def test_the_system_buttons_lie_in_the_room_beside_the_tabs(self) -> None:
        with self.session() as session:
            self.wait_for_ui(session)
            self.check_system_buttons(session)
            self.maximize(session)
            self.check_system_buttons(session)
            session.actions.click(self.move_area(session), count=2)
            self.wait_for_window(session, "double-click the move area again", "a normal window",
                lambda window: window.show_state is ShowState.NORMAL)

            for _ in range(MANY_TABS):
                session.actions.press_keys(MODIFIER, "t")

            self.make_room(session)
            window = session.read_window().bounds
            edge = Point(right(window) - EDGE_INSET, window.center.top)
            self.check_drag(session, "the right edge past the least width", edge, -2 * ROOM, 0, (0, 0, -ROOM, 0))
            self.check_system_buttons(session)

    # The title bar of macOS over the page takes no press from the page: a drag from a tab and from the plus leaves the
    # window in its place, and the plus still adds a tab. A double click on the empty part of the row maximizes the
    # window once.
    @unittest.skipUnless(sys.platform == MAC, "Only macOS has a title bar over the page.")
    def test_the_title_bar_takes_no_press_from_the_tabs(self) -> None:
        with self.session() as session:
            before = self.wait_for_ui(session)
            strip = Locators(session.read_controls()).strip()
            tabs = len(strip.tabs)

            for entry in (strip.tab(0), strip.plus):
                self.drag_by(session, Point(entry.bounds.center.left, entry.bounds.top + TITLE_BAR_INSET), DRAG, DRAG)
                session.waits.hold(f"drag {entry}", f"the window at {before.bounds}", session.read_window,
                    lambda window: window.bounds == before.bounds, REST_SECONDS)

            self.assertEqual(tabs + 1, self.tab_count(session))
            plus = Locators(session.read_controls()).strip().plus.bounds
            session.actions.click(Point(plus.left + ROOM, plus.top + TITLE_BAR_INSET), count=2)
            self.wait_for_window(session, "double-click the empty part of the row", "a maximized window",
                lambda window: window.show_state is ShowState.MAXIMIZED)
            session.waits.hold("double-click the empty part of the row", "the window maximized", session.read_window,
                lambda window: window.show_state is ShowState.MAXIMIZED, REST_SECONDS)

    # Windows finds the maximize button where the page draws it. Windows 11 shows its snap layouts over the place that
    # answers as this button.
    @windows_only
    def test_windows_finds_the_maximize_button_for_its_snap_layouts(self) -> None:
        from windows import win32

        with self.session() as session:
            self.wait_for_ui(session)
            button = self.window_button(session, WindowButton.MAXIMIZE).bounds.center
            session.waits.wait_until("ask for the part of the window under the pointer", "the maximize button",
                lambda: win32.hit_test(button), lambda found: found == MAXIMIZE_BUTTON, WAIT_SECONDS)

    # Windows finds the maximize button in the place of the page's one and nowhere else at each text size that the user
    # chooses while the app runs, also in a maximized window.
    @windows_only
    def test_the_maximize_button_keeps_its_place_at_each_text_size(self) -> None:
        with self.session() as session:
            self.wait_for_ui(session)
            self.wait_for_maximize_place(session, "start the app")
            width = self.window_button(session, WindowButton.MAXIMIZE).bounds.width

            for percent in TEXT_SIZES:
                self.set_text_size(percent)
                self.wait_for_button_width(session, width * percent / 100)
                rounding = 0 if percent == 100 else ROUNDING
                self.wait_for_maximize_place(session, f"set the text size to {percent} %", rounding)
                self.check_maximize_button(session, rounding)

    # In an app that starts with a large text, a click on the tab strip in the place that the maximize button would have
    # without it, one on the move area and one on the plus leave the window as it is. A drag of the move area moves the
    # window, the minimize button minimizes it and the maximize button maximizes it.
    @windows_only
    def test_clicks_beside_the_maximize_button_do_not_maximize_at_a_large_text_size(self) -> None:
        self.set_text_size(LARGE_TEXT)

        with self.session() as session:
            window = self.wait_for_ui(session).bounds
            self.leave_buttons(session)
            button = self.window_button(session, WindowButton.MAXIMIZE).bounds.center
            unscaled = window.left + (button.left - window.left) * 100 / LARGE_TEXT
            self.check_click_keeps_window(session, "click the tab strip", Point(unscaled, button.top))
            self.check_click_keeps_window(session, "click the move area", self.move_area(session))
            tabs = self.tab_count(session)
            self.check_click_keeps_window(session, "click the plus",
                Locators(session.read_controls()).strip().plus.bounds.center)
            session.waits.wait_until("click the plus", f"{tabs + 1} tabs", lambda: self.tab_count(session),
                lambda count: count == tabs + 1, WAIT_SECONDS)
            self.check_drag(session, "the move area", self.move_area(session), DRAG, DRAG, (DRAG, DRAG, 0, 0))
            session.actions.click(self.window_button(session, WindowButton.MINIMIZE).bounds.center)
            self.wait_for_window(session, "click the minimize button", "a minimized window",
                lambda window: window.show_state is ShowState.MINIMIZED)
            self.show_minimized_window(session)
            self.wait_for_layout(session, ROUNDING)
            self.wait_for_maximize_place(session, "show the window again", ROUNDING)
            self.check_maximize_button(session, ROUNDING)

    # Windows finds the maximize button in its place at another scale of the display, also with a large text. The window
    # gets smaller first, so that the larger one still fits the screen.
    @windows_only
    def test_the_maximize_button_keeps_its_place_at_another_display_scale(self) -> None:
        with self.session() as session:
            self.wait_for_ui(session)
            self.check_edge_drag(session, 1, 1, -3 * ROOM)
            self.wait_for_layout(session)
            width = self.window_button(session, WindowButton.MAXIMIZE).bounds.width
            self.set_display_scale(NEXT_SCALE_STEP)
            self.wait_for_button_width(session, width * NEXT_SCALE)
            self.wait_for_maximize_place(session, f"set the display scale to {NEXT_SCALE}", ROUNDING)
            self.check_maximize_button(session, ROUNDING)
            self.set_text_size(LARGE_TEXT)
            self.wait_for_button_width(session, width * NEXT_SCALE * LARGE_TEXT / 100)
            self.wait_for_maximize_place(session, f"set the text size to {LARGE_TEXT} %", ROUNDING)
            self.check_maximize_button(session, ROUNDING)

    # Windows shows its snap layouts below the pointer that rests on the maximize button, also with a large text.
    @windows_only
    def test_windows_shows_its_snap_layouts_at_a_large_text_size(self) -> None:
        from windows import win32
        self.set_text_size(LARGE_TEXT)

        with self.session() as session:
            self.wait_for_ui(session)
            button = self.window_button(session, WindowButton.MAXIMIZE).bounds.center
            session.actions.move(button)
            session.waits.wait_until("rest on the maximize button", f"a window of the class {SNAP_LAYOUTS_CLASS}",
                lambda: win32.window_class(win32.window_at(Point(button.left, button.top + ROOM))),
                lambda found: found == SNAP_LAYOUTS_CLASS, WAIT_SECONDS)

    # Each click of a fast series on the maximize button counts, so two leave the window as it was and three maximize
    # it. The window lies in the corner of the screen, where the button stays under the pointer.
    @windows_only
    def test_each_click_of_a_fast_series_on_the_maximize_button_counts(self) -> None:
        with self.session() as session:
            before = self.wait_for_ui(session).bounds
            area = free_area()
            self.check_window_drag(session, round(right(area) - right(before)), round(area.top - before.top))
            button = self.window_button(session, WindowButton.MAXIMIZE).bounds
            point = Point(button.left + button.width / 4, button.center.top)
            corner = place(session.read_window())
            session.actions.click(point, count=2)
            self.clock.sleep(UNCHANGED_SECONDS)
            window = session.read_window()
            self.assertEqual((ShowState.NORMAL, corner), (window.show_state, place(window)))
            self.wait_for_maximize_place(session, "click the maximize button twice")
            session.actions.click(point, count=3)
            self.clock.sleep(UNCHANGED_SECONDS)
            self.assertEqual(ShowState.MAXIMIZED, session.read_window().show_state)
            self.wait_for_maximize_place(session, "click the maximize button three times")

    # The edge above the maximize button still resizes the window after the window was maximized and restored.
    @windows_only
    def test_the_edge_above_the_maximize_button_resizes_the_window(self) -> None:
        with self.session() as session:
            top = self.wait_for_ui(session).bounds.top
            self.check_maximize_button(session)
            button = self.window_button(session, WindowButton.MAXIMIZE).bounds.center
            self.check_drag(session, "the edge above the maximize button", Point(button.left, top + EDGE_INSET), 0,
                DRAG, (0, DRAG, 0, -DRAG), EDGE_HOLD)

    # A click on the close button ends the app without an error.
    def test_the_close_button_ends_the_app(self) -> None:
        with self.session() as session:
            self.wait_for_ui(session)
            session.actions.click(self.window_button(session, WindowButton.CLOSE).bounds.center)
            session.expect_clean_exit("click the close button", WAIT_SECONDS)

    # The app opens again right after a close, and its page still answers once the web view of the closed app is gone.
    def test_the_app_opens_again_right_after_its_close(self) -> None:
        with self.session() as session:
            self.wait_for_ui(session)
            session.actions.click(self.window_button(session, WindowButton.CLOSE).bounds.center)
            session.expect_clean_exit("click the close button", WAIT_SECONDS)

        with self.session() as session:
            self.wait_for_ui(session)
            self.clock.sleep(REOPENED_SECONDS)
            box, = self.controls(session, Role.TEXT_BOX)
            session.actions.click(box.bounds.center)
            self.wait_for_search_box(session, "click the search box", "with the keys", lambda box: box.focused)

    # The file in which the app keeps its settings, and which is missing as before a first start. Removes it after the
    # test too.
    def missing_settings(self) -> Path:
        folder = app_data_folder() / "Config"
        shutil.rmtree(folder, ignore_errors=True)
        self.addCleanup(shutil.rmtree, folder, ignore_errors=True)
        return folder / "Setup.json"

    # Opens the list of the languages, and waits until it holds a control that accept takes. Returns that control.
    def open_languages(self, session: Session, expected: str, accept: Callable[[Control], bool]) -> Control:
        button = self.wait_for_control(session, "look for the languages", f"a button {LANGUAGE_BUTTON!r}",
            lambda control: control.role is Role.BUTTON and control.name == LANGUAGE_BUTTON)
        session.actions.click(button.bounds.center)
        return self.wait_for_control(session, "click the button of the languages", expected, accept)

    # Chooses LANGUAGE, and waits until the file holds it.
    def choose_language(self, session: Session, settings: Path) -> None:
        row = self.open_languages(session, f"a row {LANGUAGE!r}", lambda control: control.name == LANGUAGE)
        session.actions.click(row.bounds.center)
        session.waits.wait_until(f"click {LANGUAGE!r}", f"{LANGUAGE_CODE} in {settings}",
            lambda: settings.read_text("utf-8") if settings.exists() else "", lambda text: LANGUAGE_CODE in text,
            WAIT_SECONDS)

    # Requires the check mark in the list of the languages at LANGUAGE.
    def check_language(self, session: Session) -> None:
        self.open_languages(session, f"a check mark at {LANGUAGE!r}",
            lambda control: control.selected and LANGUAGE in [held.name for held in control.walk()])

    # A chosen language is there after the end of the app, also when the next start follows at once.
    def test_the_next_start_has_the_chosen_language(self) -> None:
        settings = self.missing_settings()

        with self.session() as session:
            self.wait_for_ui(session)
            self.choose_language(session, settings)

        with self.session() as session:
            self.wait_for_ui(session)
            self.check_language(session)

    # An app that starts beside a running one has the language that the user chose there. The running one ends before
    # the test looks at the other, so that no window covers it.
    def test_an_app_beside_another_one_has_the_same_language(self) -> None:
        settings = self.missing_settings()

        with self.session() as session:
            self.wait_for_ui(session)
            self.choose_language(session, settings)
            self.target = self.new_target()
            beside = self.enterContext(self.session())
            self.wait_for_ui(beside)

        self.check_language(beside)

    # An app with a damaged file of settings starts, tells the user and logs the error. It keeps the file until the
    # user changes a setting. WebKitGTK lists no text of the message, so on Linux only its button tells of it.
    def test_damaged_settings_show_a_message(self) -> None:
        settings = self.missing_settings()
        settings.parent.mkdir(parents=True)
        settings.write_text(DAMAGED_SETTINGS, "utf-8")
        app = self.target.app
        self.addCleanup(app.stop)
        app.start()
        expected = {CLOSE_MESSAGE, *([] if SYSTEM is OperatingSystem.LINUX else [DAMAGED_TITLE, DAMAGED_TEXT])}
        wait_until(self.clock, "start with damaged settings", f"the line {UI_SHOWN!r} in the app's output", self.output,
            lambda output: UI_SHOWN in output, START_SECONDS, lambda: None)
        wait_until(self.clock, "look for the message", f"the controls {expected}",
            lambda: {control.name for control in self.target.control_reader.read_controls().walk()}, expected.issubset,
            WAIT_SECONDS, lambda: None)
        wait_until(self.clock, "look into the error log", f"one entry with {DAMAGED_FILE!r}", app.new_errors,
            lambda errors: len(errors) == 1 and DAMAGED_FILE in errors[0], START_SECONDS, lambda: None)
        self.assertEqual(DAMAGED_SETTINGS, settings.read_text("utf-8"))

    # The folder in which the app keeps the .NET that it installs.
    def install_folder(self) -> Path:
        return app_data_folder() / "DotNet"

    # Puts a .NET of an older patch where the app keeps those that it installed, and returns its folder.
    def install_older_dotnet(self) -> Path:
        folder = self.install_folder() / "11.0" / "older"
        unpack_dotnet("11.0.0", folder)
        (folder / INSTALLED_MARK).touch()
        return folder

    # The folders that hold a complete .NET that the app installed.
    def installed_folders(self) -> list[Path]:
        return [mark.parent for mark in self.install_folder().glob(f"*/*/{INSTALLED_MARK}")]

    # Removes each .NET that the app installed, now and after the test.
    def remove_installed_dotnet(self) -> None:
        shutil.rmtree(self.install_folder(), ignore_errors=True)
        self.addCleanup(shutil.rmtree, self.install_folder(), ignore_errors=True)

    # What the app wrote to its output.
    def output(self) -> str:
        return "".join(self.target.app.logs().values())

    # Waits until the app wrote that its .NET program answered, and prints how long that took.
    def wait_for_answer(self, session: Session, step: str, limit_seconds: float) -> None:
        started = self.clock.now()
        session.waits.wait_until(step, f"the line {APP_ANSWERED!r} in the app's output", self.output,
            lambda output: APP_ANSWERED in output, limit_seconds)
        print(f"The .NET program answered after {self.clock.now() - started:.2f} s: {step}.")

    # The buttons with the name.
    def named_buttons(self, session: Session, name: str) -> list[Control]:
        return [button for button in self.controls(session, Role.BUTTON) if button.name == name]

    # Clicks the button that opens Microsoft's page. A program in the place of xdg-open, which opens pages on Linux,
    # writes down the address that it gets.
    def check_download_page(self, session: Session, opened: Path) -> None:
        button, = self.named_buttons(session, OPEN_PAGE)
        session.actions.click(button.bounds.center)
        session.waits.wait_until("click the button for the download page", f"the opened address {DOWNLOAD_PAGE}",
            lambda: opened.read_text() if opened.exists() else "", lambda address: address.strip() == DOWNLOAD_PAGE,
            WAIT_SECONDS)

    # Puts the program in the place of xdg-open into the folder, and returns the environment that finds it there.
    def recorder(self, folder: Path) -> dict[str, str]:
        program = folder / "xdg-open"
        program.write_text(f"#!/bin/sh\necho \"$1\" > '{folder}/opened'\n")
        program.chmod(0o755)
        return {"PATH": f"{folder}{os.pathsep}{os.environ['PATH']}"}

    # Without .NET and the internet, the app offers another try and Microsoft's page, and its UI works. Once the user
    # installed .NET by hand, another try takes it without a new start, and the app installs none. DOTNET_ROOT names the
    # one folder in which the launcher of the .NET program looks for .NET. Only Linux lets the test see which page the
    # app opens. The error log says once why the installation failed, although no .NET program runs.
    def test_a_failed_installation_offers_dotnet_by_hand(self) -> None:
        self.remove_installed_dotnet()

        with (tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as dotnet,
            tempfile.TemporaryDirectory() as programs):
            environment = {DOTNET_FOLDER: dotnet, **OFFLINE, **self.recorder(Path(programs))}

            with mock.patch.dict(os.environ, environment), self.session() as session:
                session.waits.expect_error(NOT_INSTALLED)
                self.wait_for_ui(session)
                session.waits.wait_until("start without .NET and the internet", f"a button {TRY_AGAIN!r}",
                    lambda: self.named_buttons(session, TRY_AGAIN), lambda buttons: len(buttons) == 1, START_SECONDS)

                if sys.platform not in (WINDOWS, MAC):
                    self.check_download_page(session, Path(programs, "opened"))

                self.assertNotIn(APP_ANSWERED, self.output())

                with mock.patch.dict(os.environ):
                    del os.environ["HTTPS_PROXY"]
                    unpack_dotnet("11.0.0", Path(dotnet))

                button, = self.named_buttons(session, TRY_AGAIN)
                session.actions.click(button.bounds.center)
                self.wait_for_answer(session, "try again with a .NET installed by hand", WAIT_SECONDS)
                self.assertFalse(self.install_folder().exists())

    # A start without .NET installs it, and a later start uses that .NET without the internet.
    def test_a_start_without_dotnet_installs_it(self) -> None:
        self.remove_installed_dotnet()

        with tempfile.TemporaryDirectory() as empty, mock.patch.dict(os.environ, {DOTNET_FOLDER: empty}):
            with self.session() as session:
                self.wait_for_ui(session)
                self.wait_for_answer(session, "install .NET", INSTALL_SECONDS)

            with mock.patch.dict(os.environ, OFFLINE), self.session() as session:
                self.wait_for_ui(session)
                self.wait_for_answer(session, "start without the internet", WAIT_SECONDS)

    # Whether the library of the .NET in the folder is damaged now: gone, or empty for EMPTIED_LIBRARY. Windows keeps a
    # library while a process uses it, as one of an app does for a moment after the app ended.
    def damage(self, folder: Path, library: str) -> bool:
        path, = folder.glob(f"shared/*/*/{library}")

        try:
            path.unlink()
        except PermissionError:
            return False

        if library == EMPTIED_LIBRARY:
            path.touch()

        return True

    # A start with a damaged .NET of the app installs a new one, runs on it and removes the damaged one. The error log
    # says so once.
    def test_a_damaged_dotnet_is_installed_anew(self) -> None:
        self.remove_installed_dotnet()

        with tempfile.TemporaryDirectory() as empty, mock.patch.dict(os.environ, {DOTNET_FOLDER: empty}):
            with self.session() as session:
                self.wait_for_ui(session)
                self.wait_for_answer(session, "install .NET", INSTALL_SECONDS)

            for library in DAMAGED_LIBRARIES:
                damaged, = self.installed_folders()
                wait_until(self.clock, f"damage {library}", "a library that no process uses",
                    lambda folder=damaged, name=library: self.damage(folder, name), bool, WAIT_SECONDS, lambda: None)

                with self.session() as session:
                    session.waits.expect_error(DAMAGED)

                    if library == EMPTIED_LIBRARY:
                        session.waits.expect_error(PROGRAM_ENDED)

                    self.wait_for_ui(session)
                    self.wait_for_answer(session, f"start with a damaged {library}", INSTALL_SECONDS)
                    session.waits.wait_until("remove the damaged .NET", "no folder of it", damaged.exists,
                        lambda exists: not exists, WAIT_SECONDS)
                    self.assertEqual(1, len(self.installed_folders()))

    # An app that runs on a .NET of an older patch that it installed puts the newest one beside it and leaves its own in
    # place. The next start runs on the newest one and removes the older one.
    def test_a_start_updates_the_dotnet_of_the_app(self) -> None:
        self.remove_installed_dotnet()
        older = self.install_older_dotnet()

        with tempfile.TemporaryDirectory() as empty, mock.patch.dict(os.environ, {DOTNET_FOLDER: empty}):
            with self.session() as session:
                self.wait_for_ui(session)
                self.wait_for_answer(session, "start with the older patch", WAIT_SECONDS)
                folders = session.waits.wait_until("update .NET", "a second complete .NET", self.installed_folders,
                    lambda found: len(found) > 1, INSTALL_SECONDS)
                self.assertIn(older, folders)

            with self.session() as session:
                self.wait_for_ui(session)
                self.wait_for_answer(session, "start with the newest patch", WAIT_SECONDS)
                session.waits.wait_until("remove the older patch", "no folder of the older patch", older.exists,
                    lambda exists: not exists, WAIT_SECONDS)
                self.assertEqual(1, len(self.installed_folders()))


if __name__ == "__main__":
    faulthandler.dump_traceback_later(RUN_SECONDS, exit=True)
    unittest.main(verbosity=2)
