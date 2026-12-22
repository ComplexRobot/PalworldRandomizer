from driver.control import Control
from driver.control_left_error import ControlLeftError
from driver.control_reader import ControlReader
from driver.repeating_control_reader import RepeatingControlReader


# Reads what another reader reads, after a number of reads that a control left.
class LeavingControlReader(RepeatingControlReader):
    # A control leaves during each of the first reads, as many as leaving counts. The later ones ask the reader.
    def __init__(self, reader: ControlReader, leaving: int) -> None:
        self._reader = reader
        self.leaving = leaving

    # RepeatingControlReader: the controls of the reader once no control leaves.
    def _read_once(self) -> Control:
        if self.leaving > 0:
            self.leaving -= 1
            raise ControlLeftError("a control left the window")

        return self._reader.read_controls()
