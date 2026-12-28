import io
from collections.abc import Callable, Mapping
from types import MappingProxyType

from case_fakes.browser_reaction import BrowserReaction
from case_fakes.desktop_steps import DESKTOP_STEPS
from case_fakes.fault import Fault
from case_fakes.key_press import KeyPress
from case_fakes.randomizer_app import RandomizerApp
from case_fakes.simulated_app import SimulatedApp
from case_fakes.simulated_app_controls import SimulatedAppControls
from case_fakes.simulated_browser import SimulatedBrowser
from case_fakes.simulated_drag import SimulatedDrag
from case_fakes.simulated_other_window import SimulatedOtherWindow
from case_fakes.simulated_page_contents import SimulatedPageContents
from case_fakes.simulated_page_storage import SimulatedPageStorage
from case_fakes.simulated_screen import SimulatedScreen
from cases.case import Case
from cases.case_context import CaseContext
from cases.catalog import cases_for
from cases.key_observer import KeyObserver
from cases.key_press_record import KeyPressRecord
from cases.runner import CaseRunner
from cases.shortcuts import RELOAD_KEY, TAB_MODIFIERS
from cases.supplies import Supplies
from cases.target_profile import TargetProfile
from driver.clock import Clock
from driver.input_device import InputDevice
from driver.session import Session
from driver.target import Target
from fakes.fake_clock import FakeClock

# Gives the input device of a target in a simulated browser and the key observer that its driver supplies, or None for a
# driver that supplies none. Takes the browser, the app in it and the clock.
type Observation = Callable[[SimulatedBrowser, SimulatedApp, Clock], tuple[InputDevice, KeyObserver | None]]


# The simulated browser as its own input device and key observer.
def observed_by_the_browser(browser: SimulatedBrowser, _app: SimulatedApp,
    _clock: Clock) -> tuple[InputDevice, KeyObserver]:
    return browser, browser


# A target of the simulated app for the profile, with the faults planted, a fake clock, the other window, the drag, the
# contents of the page, the pictures of the screen, in a browser the simulated browser with its input and its key
# observer, and an output that collects what the cases print.
class SimulatedTarget:
    # Builds the simulated app and its target. In a browser, the changed reactions replace those of the simulated one,
    # which starts with the closed tabs, and observe gives the input device and the key observer.
    def __init__(self, profile: TargetProfile, faults: frozenset[Fault] = frozenset(),
        changed_reactions: Mapping[KeyPress, BrowserReaction] = MappingProxyType({}), closed_browser_tabs: int = 1,
        observe: Observation = observed_by_the_browser) -> None:
        self.profile = profile
        self.clock = FakeClock()
        self.app = RandomizerApp(profile, self.clock, faults)
        device: InputDevice = self.app
        observer: KeyObserver | None = None

        if profile.browser is not None:
            browser = SimulatedBrowser(profile.browser, profile.operating_system, self.app, changed_reactions,
                closed_browser_tabs)
            device, observer = observe(browser, self.app, self.clock)

        screen = SimulatedScreen(device, self.app, self.clock, faults)
        self.target = Target(screen, self.app, self.app, self.app)
        self.supplies = Supplies(SimulatedOtherWindow(self.app), observer, SimulatedDrag(self.app, self.clock),
            self._reload, SimulatedPageContents(self.app), screen.picture, SimulatedAppControls(self.app),
            SimulatedPageStorage(self.app))
        self.output = io.StringIO()

    # Loads the page of the session again: with the reload key of the browser, and in the desktop app, which has no such
    # key, without one.
    def _reload(self, session: Session) -> None:
        if self.profile.is_desktop:
            self.app.reload()
        else:
            session.actions.press_keys(TAB_MODIFIERS[self.profile.operating_system], RELOAD_KEY)

    # Every case of the target, and on the desktop the steps that only its live tests share.
    def cases(self) -> tuple[Case, ...]:
        return cases_for(self.profile) + (DESKTOP_STEPS if self.profile.is_desktop else ())

    # Runs the case of the name in a session, as the runner does, lets its failure go on to the caller and returns the
    # key presses that the browser's observer measured.
    def run_case(self, name: str) -> tuple[KeyPressRecord, ...]:
        case = next(case for case in self.cases() if case.name == name)

        with Session(case.name, self.target, self.clock, self.output) as session:
            context = CaseContext(session, self.profile, self.supplies)
            case.run(context)

        return context.key_presses

    # A runner of every case on the target.
    def runner(self) -> CaseRunner:
        return CaseRunner(self.profile, self.target, self.clock, self.output, self.supplies)
