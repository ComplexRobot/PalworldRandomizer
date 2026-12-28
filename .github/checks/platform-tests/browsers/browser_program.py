from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path

from driver.key import Key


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
    # The key that goes from the type of the asked ending to all files in the list of types of a file dialog. Chrome
    # puts all files last, and Firefox puts them first.
    all_files_key: Key

    # The command that starts the browser with one tab for each address, in their order.
    def command(self, profile: Path, *addresses: str) -> tuple[str, ...]:
        return (str(self.executable), *self.arguments(profile), *addresses)
