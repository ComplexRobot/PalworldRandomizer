from collections.abc import Callable
from types import TracebackType
from typing import TextIO

from driver.driver_error import DriverError
from driver.input_actions import InputActions
from driver.page_account import PageAccount
from driver.step_failure import StepFailure
from driver.target import Target


# Prints why a case failed and what the target reports at that moment: an error annotation for GitHub, where the last
# press of the mouse went, what the system tells of a frozen app when the target asks for it, the files with the state
# of the app when the target saves it, the path of a picture of the screen when the target has a camera, the app
# window's controls, what the page itself tells when the target asks it, the state of the window, the app's uncaught
# errors, and the output of every process the driver started. A part that cannot be read prints the error in its place.
class EvidenceRecorder:
    # Reads from the target and the input of the case and prints to the output.
    def __init__(self, target: Target, actions: InputActions, output: TextIO) -> None:
        self._target = target
        self._actions = actions
        self._output = output

    # Prints the evidence of the failure of the case.
    def report(self, case_name: str, failure: BaseException) -> None:
        title = _escape_property(case_name)
        self._print(f"::error title={title}::" + _escape_data(f"{type(failure).__name__}: {failure}"))
        self._print_part("Last press of the mouse by the case", self._actions.describe_last_press)
        camera = self._target.camera

        # The state comes before the controls, because a read of those can wait for a frozen app.
        for heading, read in (("Signs of a frozen app", self._target.describe_freeze),
            ("Files with the state of the app", self._target.save_state)):
            if read is not None:
                self._print_part(heading, read)

        if camera is not None:
            self._print_part("Picture of the screen", lambda: camera.save_picture(case_name))

        self._print_part("Controls of the app window", self._outline)

        if self._target.describe_page is not None:
            self._print_page(self._target.describe_page)

        self._print_part("State of the app window", lambda: f"{self._target.window_reader.read_window()}")
        self._print_part("Uncaught errors of the app", lambda: "\n".join(self._target.app.new_errors()) or "None.")

        try:
            logs = self._target.app.logs()
        except DriverError as error:
            self._print(f"Output of the processes could not be read: {error}")
            return

        for name, text in logs.items():
            self._print(f"Output of {name}:\n{text}")

    # Prints what the page tells of itself. The controls come once more after it, because the page lays itself out for
    # its answer: a second list that is right shows that the first one waited for that. A page without an answer gets no
    # second list, which would say nothing and takes Safari 25 seconds to refuse. The input that the case still holds
    # tells a release that the page never got from one that the case did not send yet.
    def _print_page(self, describe_page: Callable[[], PageAccount]) -> None:
        self._print_part("Input that the case still holds", self._actions.describe_held)
        heading = "State of the page by its own script"
        account = None

        with _PrintedError(heading, self._print):
            account = describe_page()
            self._print(f"{heading}:\n{account.text}")

        if account is not None and account.answered:
            self._print_part("Controls of the app window after that", self._outline)

    # The controls of the app window, one line each.
    def _outline(self) -> str:
        return "\n".join(self._target.control_reader.read_controls().outline(0))

    # Prints the heading and the text that read returns, or the error when read fails.
    def _print_part(self, heading: str, read: Callable[[], str]) -> None:
        with _PrintedError(heading, self._print):
            self._print(f"{heading}:\n{read()}")

    # Prints the line and flushes the output, so that the line appears when it was read.
    def _print(self, line: str) -> None:
        print(line, file=self._output, flush=True)


# Prints an error of its block in the place of a part of the evidence, whatever error it is, so that neither the parts
# after it nor the failure of the case are lost.
class _PrintedError:
    # Prints with the function under the heading of the part.
    def __init__(self, heading: str, print_line: Callable[[str], None]) -> None:
        self._heading = heading
        self._print_line = print_line

    # Starts the block.
    def __enter__(self) -> None:
        pass

    # Prints the error, by its type too when it is none of the driver. Lets the end of the process through.
    def __exit__(self, kind: type[BaseException] | None, error: BaseException | None,
        traceback: TracebackType | None) -> bool:
        if not isinstance(error, Exception):
            return False

        text = f"{error}" if isinstance(error, (DriverError, StepFailure)) else repr(error)
        self._print_line(f"{self._heading} could not be read: {text}")
        return True


# Escapes the text of a workflow command's message for GitHub.
def _escape_data(text: str) -> str:
    return text.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")


# Escapes the value of a workflow command's property for GitHub.
def _escape_property(text: str) -> str:
    return _escape_data(text).replace(":", "%3A").replace(",", "%2C")
