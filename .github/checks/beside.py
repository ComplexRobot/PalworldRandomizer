# How a step of system_checks.py runs on a Mac beside other steps.
from dataclasses import dataclass


# The steps that have to pass before it starts, those that only have to end or be left out, and the command that passes
# as soon as it can start although a needed step still runs. A gentle step leaves the processor to the others when they
# need it. An urgent step starts before the others that could start too, because a long one waits for it.
@dataclass(frozen=True)
class Beside:
    needs: tuple[str, ...] = ()
    after: tuple[str, ...] = ()
    early_command: tuple[str, ...] = ()
    is_gentle: bool = True
    is_urgent: bool = False
