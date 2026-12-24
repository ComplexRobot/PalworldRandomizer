import io

from case_fakes.fault import Fault
from case_fakes.simulated_app import SimulatedApp
from case_fakes.simulated_browser import SimulatedBrowser
from case_fakes.simulated_drag import SimulatedDrag
from case_fakes.simulated_other_window import SimulatedOtherWindow
from cases.case import Case
from cases.case_context import CaseContext
from cases.catalog import cases_for
from cases.key_observer import KeyObserver
from cases.key_press_record import KeyPressRecord
from cases.runner import CaseRunner
from cases.shortcuts import TAB_MODIFIERS
from cases.supplies import Supplies
from cases.target_profile import TargetProfile
from driver.input_device import InputDevice
from driver.session import Session
from driver.target import Target
from fakes.fake_clock import FakeClock


# A target of the simulated app for the profile, with the faults planted, a fake clock, the other window, the drag, in a
# browser the simulated browser as its input and its key observer, and an output that collects what the cases print.
class SimulatedTarget:
    # Builds the simulated app and its target.
    def __init__(self, profile: TargetProfile, faults: frozenset[Fault] = frozenset()) -> None:
        self.profile = profile
        self.clock = FakeClock()
        self.app = SimulatedApp(profile.operating_system, profile.is_desktop, self.clock, faults)
        self.browser = None if profile.browser is None else \
            SimulatedBrowser(profile.browser, profile.operating_system, self.app)
        device: InputDevice = self.app if self.browser is None else self.browser
        self.target = Target(device, self.app, self.app, self.app)
        self.other_window = SimulatedOtherWindow(self.app)
        self.key_observer: KeyObserver | None = self.browser
        self.output = io.StringIO()

    # What the driver of the target supplies, in a browser with its reload key.
    @property
    def supplies(self) -> Supplies:
        return Supplies(self.other_window, self.key_observer, SimulatedDrag(self.app),
            None if self.browser is None else self._press_reload)

    # Presses the reload key of the browser in the session.
    def _press_reload(self, session: Session) -> None:
        session.actions.press_keys(TAB_MODIFIERS[self.profile.operating_system], "r")

    # Runs the case of the name in a session, as the runner does, lets its failure go on to the caller and returns the
    # key presses the simulated browser measured.
    def run_case(self, name: str) -> list[KeyPressRecord]:
        return self.run(next(case for case in cases_for(self.profile) if case.name == name))

    # Runs the case as run_case does, also one that the catalog leaves out for the target.
    def run(self, case: Case) -> list[KeyPressRecord]:
        with Session(case.name, self.target, self.clock, self.output) as session:
            context = CaseContext(session, self.profile, self.supplies)
            case.run(context)

        return context.key_presses

    # A runner of every case on the target.
    def runner(self) -> CaseRunner:
        return CaseRunner(self.profile, self.target, self.clock, self.output, self.supplies)
