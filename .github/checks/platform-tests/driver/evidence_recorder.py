from collections.abc import Callable
from typing import TextIO

from driver.driver_error import DriverError
from driver.step_failure import StepFailure
from driver.target import Target


# Prints why a case failed and what the target reports at that moment: an error annotation for GitHub, what the system
# tells of a frozen app when the target asks for it, the files with the state of the app when the target saves it, the
# path of a picture of the screen when the target has a camera, the app window's controls and state, the app's uncaught
# errors, and the output of every process the driver started. A part that cannot be read prints the driver's error or
# failed step in its place.
class EvidenceRecorder:
    # Reads from the target and prints to the output.
    def __init__(self, target: Target, output: TextIO) -> None:
        self._target = target
        self._output = output

    # Prints the evidence of the failure of the case.
    def report(self, case_name: str, failure: BaseException) -> None:
        title = _escape_property(case_name)
        self._print(f"::error title={title}::" + _escape_data(f"{type(failure).__name__}: {failure}"))
        camera = self._target.camera

        # The state comes before the controls, because a read of those can wait for a frozen app.
        for heading, read in (("Signs of a frozen app", self._target.describe_freeze),
            ("Files with the state of the app", self._target.save_state)):
            if read is not None:
                self._print_part(heading, read)

        if camera is not None:
            self._print_part("Picture of the screen", lambda: camera.save_picture(case_name))

        self._print_part("Controls of the app window",
            lambda: "\n".join(self._target.control_reader.read_controls().outline(0)))
        self._print_part("State of the app window", lambda: f"{self._target.window_reader.read_window()}")
        self._print_part("Uncaught errors of the app", lambda: "\n".join(self._target.app.new_errors()) or "None.")

        try:
            logs = self._target.app.logs()
        except DriverError as error:
            self._print(f"Output of the processes could not be read: {error}")
            return

        for name, text in logs.items():
            self._print(f"Output of {name}:\n{text}")

    # Prints the heading and the text that read returns, or the driver's error or failed step when read fails.
    def _print_part(self, heading: str, read: Callable[[], str]) -> None:
        try:
            text = read()
        except (DriverError, StepFailure) as error:
            self._print(f"{heading} could not be read: {error}")
            return

        self._print(f"{heading}:\n{text}")

    # Prints the line and flushes the output, so that the line appears when it was read.
    def _print(self, line: str) -> None:
        print(line, file=self._output, flush=True)


# Escapes the text of a workflow command's message for GitHub.
def _escape_data(text: str) -> str:
    return text.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")


# Escapes the value of a workflow command's property for GitHub.
def _escape_property(text: str) -> str:
    return _escape_data(text).replace(":", "%3A").replace(",", "%2C")
