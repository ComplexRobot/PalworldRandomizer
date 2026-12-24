import os
from pathlib import Path


# The published desktop app that DESKTOP_APP names.
def desktop_executable() -> Path:
    return Path(os.environ["DESKTOP_APP"]).resolve()
