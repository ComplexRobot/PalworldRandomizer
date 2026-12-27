from dataclasses import dataclass

# The width of the panel at its start.
PANEL_WIDTH = 200


# The panel of the page that a tab of the simulated app opened: whether it is hidden to a strip, whether its button or
# its strip has the keys, and its width while it is open.
@dataclass(eq=False)
class SimulatedPanel:
    is_hidden: bool = False
    has_keys: bool = False
    width: float = PANEL_WIDTH
