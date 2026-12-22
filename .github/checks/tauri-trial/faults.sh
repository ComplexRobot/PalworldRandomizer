# Usage: bash .github/checks/tauri-trial/faults.sh <Python>
# Plants each fault in the host that DESKTOP_APP names and passes when the check that watches for it fails by its name.
set -uo pipefail
status=0

# Runs the command after the first two arguments with the planted fault, and expects it to fail with the text.
expect() {
    local fault=$1 text=$2 output
    shift 2

    if [[ "$RUNNER_OS" == Windows ]]; then
        # This dialog of the hosted machine opens by itself and keeps the foreground.
        taskkill //F //IM SystemPropertiesPerformance.exe > /dev/null 2>&1
    fi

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

live=("$1" -B .github/checks/tauri-trial/live_trial.py)
expect no-splash "Splash: a start showed" "$1" -B .github/checks/tauri-trial/speed.py 1 "Tauri=$DESKTOP_APP"
expect silent-ends "Web end:" "${live[@]}" TrialTests.test_end_of_the_page_process_is_told
expect silent-ends "App end:" "${live[@]}" TrialTests.test_end_of_the_app_process_ends_the_host
expect app-process-stays "Leftover:" "${live[@]}" TrialTests.test_no_process_stays_after_the_host_was_killed
expect fixed-size "Edges:" "${live[@]}" TrialTests.test_each_edge_resizes_the_window

if [[ "$RUNNER_OS" == Windows ]]; then
    expect no-snap-layouts "Snap layouts:" "${live[@]}" TrialTests.test_snap_layouts_open
    expect one-folder "The web view did not open" "$1" -B .github/checks/platform-tests/live_desktop.py
    expect late-drag "Edges:" "${live[@]}" TrialTests.test_each_edge_resizes_the_window
    expect file-drops "Drop:" "${live[@]}" TrialTests.test_html_drag_and_drop_works_in_the_page
    expect browser-keys "Browser keys:" "${live[@]}" TrialTests.test_keys_of_the_browser_do_nothing
    expect fixed-size "Snap:" "${live[@]}" TrialTests.test_windows_and_left_snaps_the_window
fi

if [[ "$RUNNER_OS" == Linux ]]; then
    expect late-drag "drag the move area:" "$1" -B .github/checks/platform-tests/live_desktop.py \
        DesktopTests.test_a_drag_of_the_move_area_moves_the_window
    expect page-edges "Edges:" "${live[@]}" TrialTests.test_each_edge_resizes_the_window
    expect page-outside "showed no UI" "$1" -B .github/checks/tauri-trial/speed.py 1 "Tauri=$DESKTOP_APP"
fi

exit "$status"
