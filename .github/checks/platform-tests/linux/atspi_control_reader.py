from driver.control import Control
from driver.rectangle import Rectangle
from driver.repeating_control_reader import RepeatingControlReader
from driver.role import Role
from linux.accessible_frames import AccessibleFrames, children, control_call
from linux.atspi import Atspi
from linux.linux_app_process import LinuxAppProcess

ROLES = {
    Atspi.Role.DOCUMENT_FRAME: Role.DOCUMENT,
    Atspi.Role.PUSH_BUTTON: Role.BUTTON,
    Atspi.Role.TOGGLE_BUTTON: Role.BUTTON,
    Atspi.Role.PAGE_TAB_LIST: Role.TAB_LIST,
    Atspi.Role.PAGE_TAB: Role.TAB,
    Atspi.Role.ENTRY: Role.TEXT_BOX,
}
WHOLE_TEXT = (0, -1)

# The offset that a text box reports in place of a caret's.
NO_CARET = -1


# Reads the app window's live controls from the AT-SPI accessibility bus: the frame of the app's process with every
# control it holds, each with its role, name, place on the screen, focus and selection, and for a text box its text
# and caret from the AT-SPI text interface. A row of a menu with a check mark counts as selected.
class AtspiControlReader(RepeatingControlReader):
    # Reads the frame of the app's process.
    def __init__(self, frames: AccessibleFrames, app: LinuxAppProcess) -> None:
        self._frames = frames
        self._app = app

    # RepeatingControlReader: the app's frame with its controls. Fails unless the app has exactly one frame on the
    # bus.
    def _read_once(self) -> Control:
        return _control(self._frames.only_frame(self._app.process_id))


# The place of the caret in the value of the text box, or None when the text box reports none. WebKitGTK also reports
# none for an empty text box with the caret in it, where the caret has only one place.
def _caret(text_box: Atspi.Accessible, value: str) -> int | None:
    offset = Atspi.Text.get_caret_offset(text_box)

    if offset != NO_CARET:
        return offset

    return None if value else 0


# The control that the accessible reports now, with the controls it holds.
def _control(accessible: Atspi.Accessible) -> Control:
    with control_call("read the controls of the app's frame", accessible):
        role = ROLES.get(accessible.get_role(), Role.OTHER)
        extents = accessible.get_extents(Atspi.CoordType.SCREEN)
        states = accessible.get_state_set()
        name = accessible.get_name()
        text_box = role is Role.TEXT_BOX
        value = Atspi.Text.get_text(accessible, *WHOLE_TEXT) if text_box else ""
        caret = _caret(accessible, value) if text_box else None
        held = children(accessible)

    return Control(role, name, Rectangle(extents.x, extents.y, extents.width, extents.height), value, caret,
        states.contains(Atspi.StateType.FOCUSED),
        states.contains(Atspi.StateType.SELECTED) or states.contains(Atspi.StateType.CHECKED),
        tuple(_control(child) for child in held))
