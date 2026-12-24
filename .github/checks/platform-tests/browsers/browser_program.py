from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path


# How to run one installed browser with a profile of its own and nothing over its page: no first-run page, no question,
# no notice and no offer to translate.
@dataclass(frozen=True)
class BrowserProgram:
    executable: Path
    # The arguments that every start takes, for the folder of the profile.
    arguments: Callable[[Path], tuple[str, ...]]
    # The text of each file that a fresh profile holds before the first start, by its path in the profile.
    settings_files: Mapping[str, str]
    # The names of the files in the profile that the browser writes its log to.
    log_files: tuple[str, ...]

    # The command that starts the browser with the address in its one tab. While the browser runs with the profile, the
    # same command opens the address in a new last tab of the running browser, selects it and ends.
    def command(self, profile: Path, address: str) -> tuple[str, ...]:
        return (str(self.executable), *self.arguments(profile), address)
