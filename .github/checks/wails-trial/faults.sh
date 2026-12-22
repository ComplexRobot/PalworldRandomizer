# Usage: bash .github/checks/wails-trial/faults.sh <Python>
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

live=("$1" -B .github/checks/wails-trial/live_trial.py)
expect silent-ends "Web end:" "${live[@]}" TrialTests.test_end_of_the_page_process_is_told
expect silent-ends "App end:" "${live[@]}" TrialTests.test_end_of_the_app_process_ends_the_host
expect app-process-stays "Leftover:" "${live[@]}" TrialTests.test_no_process_stays_after_the_host_was_killed
expect open-port "Ports:" "${live[@]}" TrialTests.test_no_port_is_open
expect no-edges "Edges:" "${live[@]}" TrialTests.test_a_drag_of_each_edge_resizes

if [[ "$RUNNER_OS" == Windows ]]; then
    expect browser-keys "Browser keys:" "${live[@]}" TrialTests.test_keys_of_the_browser_do_nothing
    expect no-snap "Snap:" "${live[@]}" TrialTests.test_windows_and_left_snaps_the_window
    expect no-webview2-silent "WebView2 message:" "${live[@]}" \
        TrialTests.test_missing_webview2_is_explained
fi

expect no-splash "Splash: a start showed" "$1" -B .github/checks/wails-trial/speed.py 1 "Wails=$DESKTOP_APP"
exit "$status"
