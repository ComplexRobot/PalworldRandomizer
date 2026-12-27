from dataclasses import dataclass

from case_fakes.simulated_contents import SimulatedContents


# A tab of the simulated app: the text of its page's search box, the caret's place in it and the contents that a case
# brought into the page, if any.
@dataclass(eq=False)
class SimulatedTab:
    text: str = ""
    caret: int = 0
    contents: SimulatedContents | None = None
