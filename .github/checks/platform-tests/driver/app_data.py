import os
import sys
from pathlib import Path

from driver.systems import MAC, WINDOWS

APP_FOLDER = "Palworld-Randomizer"

# The folder of the settings in the folder of the app, and the files in it: that with the settings of the app and that
# with those of the randomizer.
CONFIG_FOLDER = "Config"
SETTINGS_FILE = "Setup.json"
RANDOMIZER_FILE = "RandomizerSettings.json"

# The folder with which the browser app starts the key of every settings file in the local storage of its page.
SETTINGS_FOLDER = f"{APP_FOLDER}/{CONFIG_FOLDER}/"

# The title of the app, which its window and its page have.
APP_TITLE = "Palworld Randomizer"

# The name of the button that closes a toast.
CLOSE_MESSAGE = "Close notification"

# The version of .NET that the app needs.
DOTNET_VERSION = "11.0"


# The folder in which the desktop app keeps its data: in LOCALAPPDATA on Windows, in Library/Application Support on
# macOS, and on Linux in XDG_DATA_HOME, or in ~/.local/share when that is not set.
def app_data_folder() -> Path:
    if sys.platform == WINDOWS:
        return Path(os.environ["LOCALAPPDATA"], APP_FOLDER)

    if sys.platform == MAC:
        return Path.home() / "Library" / "Application Support" / APP_FOLDER

    return Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share", APP_FOLDER)


# The error log of the desktop app.
def error_log_path() -> Path:
    return app_data_folder() / "Logs" / "errors.log"


# The file in which the desktop app keeps its settings, among them the paths of the game files.
def settings_path() -> Path:
    return app_data_folder() / CONFIG_FOLDER / SETTINGS_FILE


# The folder in which the app keeps the icons of the game as PNG files.
def images_folder() -> Path:
    return app_data_folder() / "Images"


# The folder in which the app gives each web view a numbered folder of its own.
def web_views_folder() -> Path:
    return app_data_folder() / "WebView"


# The folder in which the app keeps its .NET program, in a folder for each version of the app.
def program_folder() -> Path:
    return app_data_folder() / "Program"


# The folder in which the app keeps each .NET that it installs, by its version.
def dotnet_folder() -> Path:
    return app_data_folder() / "DotNet"
