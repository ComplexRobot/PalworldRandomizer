import subprocess
from pathlib import Path

from cases.other_window import OtherWindow
from driver.clock import Clock
from driver.rectangle import Rectangle
from macos.mac_desktop import MacDesktop, mac_desktop

# The executable of TextEdit, the text editor that comes with macOS.
TEXT_EDIT = Path("/System/Applications/TextEdit.app/Contents/MacOS/TextEdit")


# Sets TextEdit to start with a new empty document in place of its open panel, so that its first window is a standard
# window.
def start_text_edit_with_a_new_document() -> None:
    subprocess.run(["defaults", "write", "com.apple.TextEdit", "NSShowAppCentricOpenPanelInsteadOfUntitledFile",
        "-bool", "false"], check=True)


# A window of TextEdit as the other window of the cases: TextEdit started in the foreground with its window placed
# over the area, and stopped again.
class TextEditWindow(OtherWindow):
    # Waits on the clock while TextEdit starts.
    def __init__(self, clock: Clock) -> None:
        self._clock = clock
        self._text_edit: MacDesktop | None = None

    # Starts TextEdit with a new document, waits until its window is in the foreground and places the window over the
    # area.
    def open_over(self, area: Rectangle) -> None:
        start_text_edit_with_a_new_document()
        self._text_edit = mac_desktop(TEXT_EDIT, self._clock)
        self._text_edit.app.start()
        self._text_edit.window.place(area)

    # Stops TextEdit when it was started.
    def close(self) -> None:
        if self._text_edit is not None:
            self._text_edit.app.stop()
            self._text_edit = None
