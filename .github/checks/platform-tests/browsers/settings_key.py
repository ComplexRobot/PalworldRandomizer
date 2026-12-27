# The key of the settings of the app in the local storage of its page, and the folder with which the key of every
# settings file starts.
from driver.app_data import APP_FOLDER, CONFIG_FOLDER, SETTINGS_FILE

SETTINGS_FOLDER = f"{APP_FOLDER}/{CONFIG_FOLDER}/"
SETTINGS_KEY = f"{SETTINGS_FOLDER}{SETTINGS_FILE}"
