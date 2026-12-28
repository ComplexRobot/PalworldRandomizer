from collections.abc import Iterator

from driver.control import Control
from driver.control_reader import ControlReader
from driver.role import Role
from driver.step_failure import StepFailure
from driver.transient_error import TransientError


# Reads the controls of the page in a browser window, with the page's document as their root, so that no control of the
# browser's own toolbar, tabs or address bar counts as one of the app.
class PageControlReader(ControlReader):
    # Finds the page in the controls that a system's reader reads of the whole browser window.
    def __init__(self, window_controls: ControlReader) -> None:
        self._window_controls = window_controls

    # ControlReader: the page's document. Fails the step when the window holds none, not counting the window itself and
    # the documents inside a page. Raises a TransientError when it holds several, because a browser can list a second
    # one for a moment. A wait and a hold then read again.
    def read_controls(self) -> Control:
        window = self._window_controls.read_controls()
        documents = [document for child in window.children for document in _documents(child)]

        if len(documents) == 1:
            return documents[0]

        failure = StepFailure("find the page", "exactly one document in the browser window",
            f"{len(documents)} documents in\n" + "\n".join(window.outline(0)))

        if documents:
            raise TransientError(f"{failure}")

        raise failure


# The controls of the browser itself in the window, depth first: every control but the window and those of a page.
def controls_outside_page(window: Control) -> Iterator[Control]:
    for child in window.children:
        if child.role != Role.DOCUMENT:
            yield child
            yield from controls_outside_page(child)


# Whether the page shows a text box.
def shows_text_box(page: Control) -> bool:
    return any(control.role == Role.TEXT_BOX for control in page.walk())


# The outermost documents among the control and the controls it holds.
def _documents(control: Control) -> Iterator[Control]:
    if control.role == Role.DOCUMENT:
        yield control
        return

    for child in control.children:
        yield from _documents(child)
