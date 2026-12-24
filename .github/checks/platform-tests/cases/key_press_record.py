from dataclasses import dataclass

from cases.key_delivery import KeyDelivery


# One key press of a case in a browser as its driver measured it, which the runner prints with the case's verdict, so
# that the output tells which presses the app received and which the browser kept.
@dataclass(frozen=True)
class KeyPressRecord:
    # The chord as a user reads it.
    chord: str
    # Where the chord went: DELIVERED, DELIVERED_AND_HANDLED, FOCUS_TAKEN or INTERCEPTED.
    delivery: KeyDelivery
    # The browser's state at the press, in words.
    browser_state: str
    # What the driver saw, in words.
    evidence: str
    # The headless tests that cover the app's reaction to the chord.
    headless_tests: tuple[str, ...]

    # Whether the browser kept the chord, so that only the headless tests cover the app's reaction to it.
    @property
    def kept(self) -> bool:
        return self.delivery == KeyDelivery.INTERCEPTED

    # The press in words, such as "Control+T kept by the browser with 2 browser tabs, 1 closed: ...; the headless
    # tests Control keys add, close and bring back tabs cover the app's reaction".
    @property
    def text(self) -> str:
        measured = f"{self.chord} {self.delivery.value} with {self.browser_state}: {self.evidence}"
        return f"{measured}; the headless tests {', '.join(self.headless_tests)} cover the app's reaction" \
            if self.kept else measured
