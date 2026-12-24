# A window of another program, from which a user drags a file, a link or a text. Each system shows it with a program
# that it already has: PowerShell on Windows, the script runner of macOS and GTK on Linux.
import os
import subprocess
import sys
import threading
from types import TracebackType
from typing import Self

from driver.driver_error import DriverError
from driver.point import Point

SIZE = 80
START_SECONDS = 30
READY = "ready"

# The environment variables that tell the program what a drag holds and where the window lies.
KIND = "DRAG_KIND"
VALUE = "DRAG_VALUE"
LEFT = "DRAG_LEFT"
TOP = "DRAG_TOP"
WIDTH = "DRAG_SIZE"

# The kinds of a drag. An address is that of a file or of a page on the internet.
ADDRESS = "address"
TEXT = "text"

WINDOWS_PROGRAM = r"""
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
$form.Add_MouseDown({ [void]$form.DoDragDrop($data, 'Copy') })
$form.Add_Shown({ [Console]::WriteLine('ready') })
[System.Windows.Forms.Application]::Run($form)
"""

MAC_PROGRAM = r"""
ObjC.import("AppKit");
const read = name => ObjC.unwrap($.NSProcessInfo.processInfo.environment.objectForKey(name));
const [left, top, size] = ["DRAG_LEFT", "DRAG_TOP", "DRAG_SIZE"].map(name => Number(read(name)));
const value = $(read("DRAG_VALUE"));
const data = read("DRAG_KIND") === "text" ? value : $.NSURL.URLWithString(value);
ObjC.registerSubclass({
    name: "DragSourceView",
    superclass: "NSView",
    protocols: ["NSDraggingSource"],
    methods: {
        "acceptsFirstMouse:": { types: ["bool", ["id"]], implementation: function () { return true; } },
        "draggingSession:sourceOperationMaskForDraggingContext:": {
            types: ["unsigned long", ["id", "long"]],
            implementation: function () { return 1; },
        },
        "mouseDown:": {
            types: ["void", ["id"]],
            implementation: function (event) {
                const item = $.NSDraggingItem.alloc.initWithPasteboardWriter(data);
                item.setDraggingFrameContents($.NSMakeRect(0, 0, size, size), $.NSImage.imageNamed("NSCaution"));
                view.beginDraggingSessionWithItemsEventSource($.NSArray.arrayWithObject(item), event, view);
            },
        },
    },
});
const app = $.NSApplication.sharedApplication;
app.setActivationPolicy(1);
const height = $.NSScreen.screens.objectAtIndex(0).frame.size.height;
const panel = $.NSWindow.alloc.initWithContentRectStyleMaskBackingDefer(
    $.NSMakeRect(left, height - top - size, size, size), 0, 2, false);
const view = $.DragSourceView.alloc.initWithFrame($.NSMakeRect(0, 0, size, size));
panel.setContentView(view);
panel.setLevel(3);
panel.orderFrontRegardless;
$.NSFileHandle.fileHandleWithStandardOutput.writeData($("ready\n").dataUsingEncoding(4));
app.run;
"""

LINUX_PROGRAM = r"""
import os
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gdk, Gtk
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
window.show_all()
Gtk.main()
"""

COMMANDS = {
    "win32": ["powershell", "-NoProfile", "-Command", WINDOWS_PROGRAM],
    "darwin": ["osascript", "-l", "JavaScript", "-e", MAC_PROGRAM],
    "linux": [sys.executable, "-B", "-c", LINUX_PROGRAM],
}


# The window, a square over all other windows that shows while the with statement runs.
class DragSource:
    # Offers the value of the kind to each drag that starts in the window with this upper left corner.
    def __init__(self, kind: str, value: str, corner: Point) -> None:
        self._corner = corner
        self._variables = {KIND: kind, VALUE: value, LEFT: str(round(corner.left)), TOP: str(round(corner.top)),
            WIDTH: str(SIZE)}
        self._process: subprocess.Popen[str] | None = None

    # The middle of the window.
    @property
    def center(self) -> Point:
        return Point(self._corner.left + SIZE / 2, self._corner.top + SIZE / 2)

    # Starts the program and waits until its window shows. Fails with its output when it ends first or takes too long.
    def __enter__(self) -> Self:
        self._process = subprocess.Popen(COMMANDS[sys.platform], env={**os.environ, **self._variables}, text=True,
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        limit = threading.Timer(START_SECONDS, self._process.kill)
        limit.start()
        written = []

        for line in self._process.stdout:
            written.append(line)

            if line.strip() == READY:
                limit.cancel()
                return self

        limit.cancel()
        self._stop()
        raise DriverError(f"the window to drag from did not show within {START_SECONDS} seconds: {''.join(written)}")

    # Closes the window.
    def __exit__(self, kind: type[BaseException] | None, failure: BaseException | None,
        traceback: TracebackType | None) -> None:
        self._stop()

    # Ends the program and prints what it wrote after its window showed, such as an error of its script.
    def _stop(self) -> None:
        self._process.kill()
        written, _ = self._process.communicate()

        if written:
            print(f"The window to drag from wrote: {written}", flush=True)
