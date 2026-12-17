from dataclasses import dataclass


# A tab of the simulated app: the text of its page's search box and the caret's place in it.
@dataclass(eq=False)
class SimulatedTab:
    text: str = ""
    caret: int = 0
