from driver.target import Target
from fakes.fake_app_process import FakeAppProcess
from fakes.fake_clock import FakeClock
from fakes.fake_control_reader import FakeControlReader
from fakes.fake_input_device import FakeInputDevice
from fakes.fake_window_reader import FakeWindowReader


# A Target of fakes that note what they are asked in one list of events, in order, with a fake clock.
class FakeTarget:
    # Builds the fakes and the target.
    def __init__(self) -> None:
        self.events: list[str] = []
        self.clock = FakeClock()
        self.input_device = FakeInputDevice(self.events)
        self.control_reader = FakeControlReader(self.events)
        self.window_reader = FakeWindowReader(self.events)
        self.app = FakeAppProcess(self.events)
        self.target = Target(self.input_device, self.control_reader, self.window_reader, self.app)

    # The events without the reads of the window, which are the input that a step sent.
    def inputs(self) -> list[str]:
        return [event for event in self.events if event != "read window"]
