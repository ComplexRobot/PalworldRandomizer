# A window of another program, from which a user drags a file, a link or a text. Each system shows it with a program
# that it already has: PowerShell on Windows, the script runner of macOS and GTK on Linux.
import os
import subprocess
import sys
import threading
from types import TracebackType
from typing import Self

from cases.drag_kind import DragKind
from driver.driver_error import DriverError
from driver.point import Point
from driver.systems import LINUX, MAC, WINDOWS
from macos.script_runner import SCRIPT_RUNNER

# The width and the height of the window, and how far from one of its lower corners a drag starts. The first step of a
# drag up or to the other side ends in the window, because Mutter breaks a drag off when the pointer has left the window
# before Mutter takes the drag over from it, which took more than half a second at times.
SIZE = 400
START_INSET = 10

# The seconds for the window to show and for a drag to end.
WAIT_SECONDS = 30

# The words that the program writes: the first once its window shows and takes a press, the second, on Linux alone, once
# the window manager has taken a drag over, and the third at the end of a drag, before the place of the pointer.
READY = "ready"
TAKEN_OVER = "taken-over"
ENDED = "ended"

# The environment variables that tell the program what a drag holds and where the window lies.
KIND = "DRAG_KIND"
VALUE = "DRAG_VALUE"
LEFT = "DRAG_LEFT"
TOP = "DRAG_TOP"
SIDE = "DRAG_SIZE"

# Windows gives a program that does not know the scale of the display other places than the pointer has.
WINDOWS_PROGRAM = r"""
$call = '[DllImport("user32.dll")] public static extern bool SetProcessDPIAware();'
[void](Add-Type -Name Display -Namespace Drag -MemberDefinition $call -PassThru)::SetProcessDPIAware()
Add-Type -AssemblyName System.Windows.Forms
$data = New-Object System.Windows.Forms.DataObject
$value = $env:DRAG_VALUE
if ($env:DRAG_KIND -eq 'text') {
    $data.SetText($value)
} elseif (([Uri]$value).IsFile) {
    $files = New-Object System.Collections.Specialized.StringCollection
    [void]$files.Add(([Uri]$value).LocalPath)
    $data.SetFileDropList($files)
} else {
    $bytes = [Text.Encoding]::Unicode.GetBytes($value + [char]0)
    $data.SetData('UniformResourceLocatorW', (New-Object IO.MemoryStream(, $bytes)))
    $data.SetText($value)
}
$form = New-Object System.Windows.Forms.Form
$form.FormBorderStyle = 'None'
$form.StartPosition = 'Manual'
$form.ShowInTaskbar = $false
$form.TopMost = $true
$form.SetBounds($env:DRAG_LEFT, $env:DRAG_TOP, $env:DRAG_SIZE, $env:DRAG_SIZE)
$form.Add_MouseDown({
    [void]$form.DoDragDrop($data, 'Copy')
    $end = [System.Windows.Forms.Cursor]::Position
    [Console]::WriteLine("ended $($end.X) $($end.Y)")
})
$form.Add_Shown({ [Console]::WriteLine('ready') })
[System.Windows.Forms.Application]::Run($form)
"""

# The drag carries a small picture with the pointer in its middle, wherever in the window it starts. A large one covers
# parts of the page that a test looks at before the drop.
# The first numbers are constants of AppKit: NSUTF8StringEncoding, NSDragOperationCopy, NSWindowOcclusionStateVisible,
# NSApplicationActivationPolicyAccessory, NSWindowStyleMaskBorderless, NSBackingStoreBuffered and NSFloatingWindowLevel.
# acceptsFirstMouse: takes its type from NSView, because its answer is a char on an Intel Mac and a bool on the others.
MAC_PROGRAM = r"""
ObjC.import("AppKit");
const utf8Encoding = 4;
const copyOperation = 1;
const visibleState = 2;
const accessoryPolicy = 1;
const borderlessStyle = 0;
const bufferedStore = 2;
const floatingLevel = 3;
const pictureSize = 16;
const read = name => ObjC.unwrap($.NSProcessInfo.processInfo.environment.objectForKey(name));
const [left, top, size] = ["DRAG_LEFT", "DRAG_TOP", "DRAG_SIZE"].map(name => Number(read(name)));
const value = $(read("DRAG_VALUE"));
const data = read("DRAG_KIND") === "text" ? value : $.NSURL.URLWithString(value);
const output = $.NSFileHandle.fileHandleWithStandardOutput;
const write = line => output.writeData($(`${line}\n`).dataUsingEncoding(utf8Encoding));
ObjC.registerSubclass({
    name: "DragSourceView",
    superclass: "NSView",
    protocols: ["NSDraggingSource", "NSWindowDelegate"],
    methods: {
        "acceptsFirstMouse:": function () { return true; },
        "draggingSession:sourceOperationMaskForDraggingContext:": {
            types: ["unsigned long", ["id", "long"]],
            implementation: function () { return copyOperation; },
        },
        "draggingSession:endedAtPoint:operation:": function (session, point) {
            write(`ended ${point.x} ${height - point.y}`);
        },
        "windowDidChangeOcclusionState:": function () {
            if (panel.occlusionState & visibleState) {
                write("ready");
            }
        },
        "mouseDown:": {
            types: ["void", ["id"]],
            implementation: function (event) {
                const item = $.NSDraggingItem.alloc.initWithPasteboardWriter(data);
                const pointer = event.locationInWindow;
                const corner = [pointer.x - pictureSize / 2, pointer.y - pictureSize / 2];
                item.setDraggingFrameContents($.NSMakeRect(...corner, pictureSize, pictureSize),
                    $.NSImage.imageNamed("NSCaution"));
                view.beginDraggingSessionWithItemsEventSource($.NSArray.arrayWithObject(item), event, view);
            },
        },
    },
});
const app = $.NSApplication.sharedApplication;
app.setActivationPolicy(accessoryPolicy);
const height = $.NSScreen.screens.objectAtIndex(0).frame.size.height;
const panel = $.NSWindow.alloc.initWithContentRectStyleMaskBackingDefer(
    $.NSMakeRect(left, height - top - size, size, size), borderlessStyle, bufferedStore, false);
const view = $.DragSourceView.alloc.initWithFrame($.NSMakeRect(0, 0, size, size));
panel.setContentView(view);
panel.setDelegate(view);
panel.setLevel(floatingLevel);
panel.orderFrontRegardless;
app.run;
"""

# Mutter takes a drag over when it hears that the program owns the selection of the drag, which GTK claims right after
# the signal drag-begin. The X server hands Mutter its events in their order, so when Mutter answers a later question
# for WM_S0, the selection that each window manager owns, it has taken the drag over.
# GTK holds each move of the pointer back until Mutter reports that it drew the last frame of the window. Mutter can
# miss the first frame of a new window, because it reads the window's frame counter and only then asks for word of its
# changes. That report never comes, and the drag does not begin. So no window of the program waits for the reports, not
# even the one that GTK opens for the moves of a drag.
LINUX_PROGRAM = r"""
import os
import gi
gi.require_version("Gtk", "3.0")
gi.require_version("GdkX11", "3.0")
from gi.repository import Gdk, GdkX11, GLib, GObject, Gtk
GObject.add_emission_hook(Gtk.Widget, "realize",
    lambda widget: widget.get_window().set_frame_sync_enabled(False) is None)
is_text = os.environ["DRAG_KIND"] == "text"
value = os.environ["DRAG_VALUE"]
window = Gtk.Window(type=Gtk.WindowType.POPUP)
window.move(int(os.environ["DRAG_LEFT"]), int(os.environ["DRAG_TOP"]))
window.set_default_size(int(os.environ["DRAG_SIZE"]), int(os.environ["DRAG_SIZE"]))
window.drag_source_set(Gdk.ModifierType.BUTTON1_MASK, [], Gdk.DragAction.COPY)
window.drag_source_add_text_targets() if is_text else window.drag_source_add_uri_targets()
window.connect("drag-data-get", lambda source, context, data, info, time:
    data.set_text(value, -1) if is_text else data.set_uris([value]))
window.connect("map-event", lambda source, event: print("ready", flush=True))
window.connect("drag-begin", lambda source, context: GLib.idle_add(lambda: Gtk.selection_convert(window,
    Gdk.atom_intern("WM_S0", False), Gdk.atom_intern("TIMESTAMP", False), Gdk.CURRENT_TIME) is None))
window.connect("selection-received", lambda source, data, time:
    print("taken-over", flush=True) if data.get_length() > 0 else None)
window.connect("drag-end", lambda source, context:
    print("ended", *context.get_device().get_position()[1:], flush=True))
window.show_all()
Gtk.main()
"""

COMMANDS = {
    WINDOWS: ["powershell", "-NoProfile", "-Command", WINDOWS_PROGRAM],
    MAC: [*SCRIPT_RUNNER, MAC_PROGRAM],
    LINUX: [sys.executable, "-B", "-c", LINUX_PROGRAM],
}


# The window, a square over all other windows that shows while the with statement runs.
class DragSource:
    # Offers the value of the kind to each drag that starts in the window with this upper left corner and ends at the
    # point, which lies beside or above the window.
    def __init__(self, kind: DragKind, value: str, corner: Point, end: Point) -> None:
        self._corner = corner
        self._end = end
        self._variables = {KIND: kind.value, VALUE: value, LEFT: str(round(corner.left)), TOP: str(round(corner.top)),
            SIDE: str(SIZE)}
        self._process: subprocess.Popen[str] | None = None

    # Where a drag starts: at the lower corner that is farther from its end.
    @property
    def start(self) -> Point:
        is_left = self._end.left >= self._corner.left + SIZE / 2
        inset = START_INSET if is_left else SIZE - START_INSET
        return Point(self._corner.left + inset, self._corner.top + SIZE - START_INSET)

    # Starts the program and waits until its window shows. Fails with its output when it ends first or takes too long.
    def __enter__(self) -> Self:
        self._process = subprocess.Popen(COMMANDS[sys.platform], env={**os.environ, **self._variables}, text=True,
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)

        try:
            self._read(READY, "the window to drag from did not show")
        except DriverError:
            self._stop()
            raise

        return self

    # Waits under Mutter until it has taken the drag over, and returns at once elsewhere. The pointer must be in the
    # window until then. Fails when Mutter does not take the drag over.
    def wait_until_taken_over(self) -> None:
        if runs_mutter():
            self._read(TAKEN_OVER, "Mutter did not take the drag over")

    # Waits for the end of a drag from the window and returns where it ended. Fails when none ends, as when the press
    # did not reach the window.
    def drag_end(self) -> Point:
        return Point(*map(float, self._read(ENDED, "no drag from the window ended")))

    # Closes the window.
    def __exit__(self, kind: type[BaseException] | None, failure: BaseException | None,
        traceback: TracebackType | None) -> None:
        self._stop()

    # Reads the output up to the line that starts with the word, and returns the other words of that line. Ends the
    # program and fails with the message and the output when no such line comes in time.
    def _read(self, word: str, failure: str) -> list[str]:
        limit = threading.Timer(WAIT_SECONDS, self._process.kill)
        limit.start()
        written = []

        for line in self._process.stdout:
            written.append(line)
            first, *others = line.split() or [""]

            if first == word:
                limit.cancel()
                return others

        limit.cancel()
        raise DriverError(f"{failure} within {WAIT_SECONDS} seconds: {''.join(written)}")

    # Ends the program and prints what it wrote after its window showed, such as an error of its script.
    def _stop(self) -> None:
        self._process.kill()
        written, _ = self._process.communicate()

        if written:
            print(f"The window to drag from wrote: {written}", flush=True)


# Whether Mutter manages the windows.
def runs_mutter() -> bool:
    if sys.platform != LINUX:
        return False

    from linux.mutter_input_device import has_mutter_pointer
    return has_mutter_pointer()
