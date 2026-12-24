# Usage: bash .github/checks/desktop_start.sh <Windows, Linux or macOS> [executable]
# Starts the given executable, by default the desktop app published with that profile, and passes once a window titled
# "Palworld Randomizer" is open, on Linux only once that window is viewable, the app has written that its whole UI
# shows, which is after the splash closed, and the executable then runs for 5 more seconds. On macOS,
# mac_window_title.py of the platform tests reads the title of the executable's standard window on the screen through
# the macOS driver's accessibility read of its process. When the system refuses the macOS driver the Accessibility
# permission, the check names the refusal and reads once more at once, and names it again when that read is not refused;
# it gets that one retry in a run. Fails when the window or the UI does not show within 60 seconds, when the executable
# exits first or within those 5 seconds, when the system refuses the permission after the retry, and when the executable
# adds an entry to its error log in the app data folder before the check ends. The error log takes the uncaught
# errors of the app and those of its page. Prints the seconds until the window opened and the milliseconds from the
# launch to the end of each phase of the start, and on a failure the executable's output, the window titles last listed
# and the entries it added. Keeps the executable's output, the entries it added and a picture of the screen in the
# folder desktop-start of the runner's temporary folder, and stops the executable either way. On Linux it needs a
# display, so run it in linux_session.sh.
set -euo pipefail
title="Palworld Randomizer"
limit=60
settle=5
# The start of the line that the app writes once the splash closed and its whole UI shows.
ui_shown="Phase UIShown "
poll=0.25
# The exit code of mac_window_title.py when the system refuses it the Accessibility permission.
refused=3
executable="${2:-.publish/Tauri/$1/PalworldRandomizer}"
logs="$RUNNER_TEMP/desktop-start"
mkdir -p "$logs"
output="$logs/output.txt"

# Stops the executable.
stop() {
    kill "$host"
}

case "$1" in
    Windows) titles() { powershell -NoProfile -Command "(Get-Process).MainWindowTitle"; }
        # The kill of Git Bash ends the web view of the app and leaves the app itself running for a while.
        stop() { taskkill //F //T //PID "$(cat "/proc/$host/winpid")" > /dev/null; }
        app_data="$LOCALAPPDATA" ;;
    Linux) titles() { xwininfo -root -tree | awk '$1 ~ /^0x/ { print $1 }' | xargs -r -n 1 xwininfo -id |
        awk '/Window id:/ { name = $0 } /Map State: IsViewable/ { print name }'; }
        app_data="${XDG_DATA_HOME:-$HOME/.local/share}" ;;
    macOS) titles() { python3 -B .github/checks/platform-tests/mac_window_title.py "$host"; }
        app_data="$HOME/Library/Application Support" ;;
esac

error_log="$app_data/com.complexrobot.palworld-randomizer/Logs/errors.log"
logged_before=0

if [[ -f "$error_log" ]]; then
    logged_before=$(wc -c < "$error_log")
fi

# The seconds since 1970 as a decimal number, through Python, because the Bash of macOS has no EPOCHREALTIME.
now() {
    python3 -c 'import time; print(time.time())'
}

started=$(now)
"$executable" > "$output" 2>&1 &
host=$!
trap 'stop 2> /dev/null || true' EXIT
listed=""
opened=""
settled=""
shown=""
refusal=""
first_refusal=""

while ((SECONDS < limit)); do
    sleep "$poll"
    missing="a window titled \"$title\""
    status=0
    listed=$(titles 2>&1) || status=$?

    if ((status == refused)) && [[ -z "$first_refusal" ]]; then
        echo "::warning::The macOS driver could not read the desktop host's window: $listed. Retrying the read once."
        first_refusal="$listed"
        status=0
        listed=$(titles 2>&1) || status=$?

        if ((status != refused)); then
            echo "The retried read was not refused, after the refusal of the read before it: $first_refusal."
        fi
    fi

    if ((status == refused)); then
        echo "::error::The macOS driver could not read the desktop host's window, also after its one retry: $listed."
        refusal="yes"
        break
    fi

    if [[ -z "$opened" ]] && grep -Fq "$title" <<< "$listed"; then
        echo "The desktop host opened its window after $(awk "BEGIN { print $(now) - $started }") seconds."
        opened="yes"
    fi

    if [[ -n "$opened" ]]; then
        missing="its whole UI in the open window"

        if grep -Fq "$ui_shown" "$output"; then
            shown="yes"
            break
        fi
    fi

    if ! kill -0 "$host" 2> /dev/null; then
        echo "::error::The desktop host exited after $SECONDS seconds, before it showed $missing."
        break
    fi
done

awk -v started="$started" '$1 == "Phase" { printf "%s ended %.0f ms after the launch.\n", $2, $3 - started * 1000 }' \
    "$output"

if [[ -n "$shown" ]]; then
    sleep "$settle"

    if kill -0 "$host" 2> /dev/null; then
        settled="yes"
    else
        echo "::error::The desktop host exited within $settle seconds after it showed its UI."
    fi
elif [[ -z "$refusal" ]] && kill -0 "$host" 2> /dev/null; then
    echo "::error::The desktop host did not show $missing within $limit seconds."
fi

bash .github/checks/screenshot.sh "$logs/screen.png" || echo "::warning::The picture of the screen failed."
entries=""

if [[ -f "$error_log" ]]; then
    entries=$(tail -c "+$((logged_before + 1))" "$error_log")
fi

echo "${entries:-None.}" > "$logs/new-errors.txt"

if [[ -n "$entries" ]]; then
    echo "::error::The desktop host logged errors in $error_log during its start."
elif [[ -n "$settled" ]]; then
    echo "The desktop host ran $settle more seconds and logged no error."
    exit 0
fi

echo "Output of the desktop host:"
cat "$output"
echo "Window titles last listed:"
echo "$listed"
echo "Errors the desktop host logged during its start:"
echo "${entries:-None.}"
exit 1
