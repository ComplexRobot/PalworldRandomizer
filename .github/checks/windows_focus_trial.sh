# Usage: bash .github/checks/windows_focus_trial.sh
# Runs the live Windows test of the window state and the click on it 20 times in
# one unittest call, so that every run shares one Python process as the suite
# does. unittest prints each run's result and the count of failures.
set -u

CASE=live_windows_driver.WindowsDriverTests
METHOD=test_the_window_state_follows_the_window_and_a_click_brings_it_to_the_foreground
RUNS=20
names=()

for _ in $(seq 1 "$RUNS"); do
    names+=("$CASE.$METHOD")
done

PYTHONPATH=.github/checks/platform-tests python3 -B -W error -m unittest -v "${names[@]}"
