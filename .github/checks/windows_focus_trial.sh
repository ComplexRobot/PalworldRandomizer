# Usage: bash .github/checks/windows_focus_trial.sh
# Runs the live Windows test of the window state and the click on it 20 times, each in its own Python process from
# the repository root, prints each run's result and the count of failed runs, and fails when any run failed.
set -u

CASE=live_windows_driver.WindowsDriverTests
METHOD=test_the_window_state_follows_the_window_and_a_click_brings_it_to_the_foreground
RUNS=20
failed=0

for run in $(seq 1 "$RUNS"); do
    echo "Focus trial run $run of $RUNS starts."

    if PYTHONPATH=.github/checks/platform-tests python3 -B -W error -m unittest -v "$CASE.$METHOD"; then
        result=passed
    else
        result=failed
        failed=$((failed + 1))
    fi

    echo "Focus trial run $run of $RUNS: $result"
done

echo "Focus trial: $failed of $RUNS runs failed."
[ "$failed" -eq 0 ]
