# Usage: python3 -B .github/checks/platform-tests/live_desktop.py [file to leave out, without its ending]...
# Live tests of the published desktop app that DESKTOP_APP names, one file for each part of it, through the platform
# driver of macOS, where they need the Accessibility permission. real-app-tests/ tests the app on Windows and Linux.
import sys

from desktop.live_run import run_live_tests
from desktop.saving_result import SavingResult

# The seconds after which the run counts as stuck. The 27 healthy runs on a Mac of 2026-12-27 took 898 to 1,145, with a
# median of 1,002. TEST_MINUTES in limits.py of shared-mac ends the whole test of a pull request, of which this run is a
# part.
RUN_SECONDS = 1500

# The files of the tests.
MODULES = ("live_start", "live_window", "live_tabs", "live_docking", "live_page", "live_page_scale", "live_settings",
    "live_game_files", "live_game_data", "live_member_lists", "live_dotnet", "live_program", "live_setup",
    "live_system_buttons")

if __name__ == "__main__":
    run_live_tests(RUN_SECONDS,
        *(module for module in MODULES if module not in sys.argv[1:]),
        result_class=SavingResult)
