# Usage: bash .github/checks/neoastra-trial/faults.sh <Python>
# Plants each fault in the host that DESKTOP_APP names and passes when the check that watches for it fails by its name.
set -uo pipefail
status=0

# Runs the command after the first two arguments with the planted fault, and expects it to fail with the text.
expect() {
    local fault=$1 text=$2 output
    shift 2

    if output=$(TRIAL_FAULT="$fault" "$@" 2>&1); then
        echo "::error::Fault $fault: the check passed."
        status=1
    elif grep -F "$text" <<< "$output"; then
        echo "Fault $fault: the check failed by name, with \"$text\"."
    else
        echo "::error::Fault $fault: the check failed without \"$text\":"
        echo "$output"
        status=1
    fi
}

live=("$1" -B ${PLACES:-} .github/checks/neoastra-trial/live_trial.py)
own=("$1" -B ${PLACES:-} .github/checks/neoastra-trial/neoastra_live.py)
# The first, because a fault that ends a test early leaves another window in the foreground.
if [[ "$RUNNER_OS" == Windows ]]; then
    expect no-snap "Snap:" "${live[@]}" TrialTests.test_windows_and_left_snaps_the_window
fi

expect silent-ends "Web end:" "${live[@]}" TrialTests.test_end_of_the_page_process_is_told
expect open-port "Port:" "${own[@]}" NeoAstraTests.test_no_port_is_open

if [[ "${SESSION:-}" == *xfwm4 ]]; then
    expect lost-release "Edges:" "${own[@]}" NeoAstraTests.test_each_edge_resizes
fi

if [[ "$RUNNER_OS" == Windows ]]; then
    expect late-drag "Edges:" "${live[@]}" TrialTests.test_each_edge_resizes_the_window
fi

# These two leave a window of the browser or of Windows open, which keeps the foreground from the start after them.
if [[ "$RUNNER_OS" == Windows ]]; then
    expect browser-keys "Browser keys:" "${live[@]}" TrialTests.test_keys_of_the_browser_do_nothing
    expect no-snap-layouts "Snap layouts:" "${live[@]}" TrialTests.test_snap_layouts_open
fi

# Last, because speed.py minimizes every window, after which Windows holds the foreground back.
expect no-splash "Splash: a start showed" "$1" -B .github/checks/neoastra-trial/speed.py 1 "Neo=$DESKTOP_APP"

exit "$status"
