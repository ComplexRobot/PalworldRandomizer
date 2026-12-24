import os
import sys
from pathlib import Path

APP_FOLDER = "com.complexrobot.palworld-randomizer"


# The folder in which the desktop app keeps its data: in LOCALAPPDATA on Windows, in Library/Application Support on
# macOS, and on Linux in XDG_DATA_HOME, or in ~/.local/share when that is not set.
def app_data_folder() -> Path:
    if sys.platform == "win32":
        return Path(os.environ["LOCALAPPDATA"], APP_FOLDER)

    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / APP_FOLDER

    return Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share", APP_FOLDER)


# The error log of the desktop app.
def error_log_path() -> Path:
    return app_data_folder() / "Logs" / "errors.log"
