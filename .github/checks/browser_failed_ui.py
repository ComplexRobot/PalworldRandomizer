# The checks of a start in which a file of the UI does not load, for browser_subpath.py.
from browser_app import START_SECONDS, check_logged
from browser_servers import HOST_SCRIPT
from browsers.faulty_dotnet_handler import DOTNET_SCRIPT
from driver.app_data import APP_TITLE

# The lines of text that the open splash shows, or nothing once it has closed.
SPLASH_LINES = """document.querySelector('.splash:not(.splash-close)')?.innerText.split('\\n')
    .filter(line => line !== '')"""
FAILED_START = [APP_TITLE, "The app could not start. Reload the page."]

# Whether the page has asked for the script that starts .NET, and the seconds in which the check watches for that.
DOTNET_REQUESTED = f"performance.getEntriesByType('resource').some(entry => entry.name.endsWith('/{DOTNET_SCRIPT}'))"
WATCHED_SECONDS = 2


# Checks on a server that refuses the file that the splash stays and tells the user to reload the page, that the error
# log names the file, unless it is the script that keeps the log, and that the page loads no .NET. Looks at the log
# first, because the page of a first visit can show the splash before it reloads itself.
def check_failed_ui(file_name, page, results):
    if file_name != HOST_SCRIPT:
        check_logged(page, results, f"Error log entry without {file_name}", file_name)

    told = page.waits_for(SPLASH_LINES, FAILED_START, START_SECONDS)
    page.save_screenshot(f"Start-without-{file_name}")
    results.check(f"Splash without {file_name}", told,
        f"the splash shows {page.described(SPLASH_LINES)}, expected {FAILED_START}")
    requested = page.waits_for(DOTNET_REQUESTED, True, WATCHED_SECONDS)
    results.check(f"No .NET without {file_name}", not requested,
        f"the page asked for {DOTNET_SCRIPT}: {requested}")
