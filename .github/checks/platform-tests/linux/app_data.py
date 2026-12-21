import os
from pathlib import Path

APP_DATA_FOLDER = "Palworld-Randomizer"
ERROR_LOG_NAME = "error-log.txt"


# The app's error log: error-log.txt in the app's folder in the user's data folder, which .NET takes from
# XDG_DATA_HOME, or from ~/.local/share when that is not set.
def error_log_path() -> Path:
    data = os.environ.get("XDG_DATA_HOME")
    return (Path(data) if data else Path.home() / ".local" / "share") / APP_DATA_FOLDER / ERROR_LOG_NAME
