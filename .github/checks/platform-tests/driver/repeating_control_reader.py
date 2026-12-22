from abc import abstractmethod

from driver.control import Control
from driver.control_left_error import ControlLeftError
from driver.control_reader import ControlReader

READS = 5


# A reader of a system's live controls, which reads again when a control left the window during the read, as those of a
# page do when another page takes its place. Each system's reader extends it.
class RepeatingControlReader(ControlReader):
    # ControlReader: the first read that no control left, of up to READS in a row. Fails with the ControlLeftError of
    # the last one.
    def read_controls(self) -> Control:
        for _ in range(READS - 1):
            try:
                return self._read_once()
            except ControlLeftError:
                continue

        return self._read_once()

    # Reads the controls once, as read_controls returns them. Fails with a ControlLeftError when one of them left the
    # window during the read.
    @abstractmethod
    def _read_once(self) -> Control:
        pass
