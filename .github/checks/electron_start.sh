# Usage: bash .github/checks/electron_start.sh <Windows, Linux or macOS> <executable> <name>
# Starts the executable of a desktop host and passes once a window titled "Palworld Randomizer" is open, on Linux only
# once that window is viewable, the page has closed its splash and the executable then runs for 5 more seconds. On
# macOS, mac_window_title.py of the platform tests reads the title of the executable's standard window on the screen
# through the macOS driver's accessibility read of its process, which also checks the window's role. When the system
# refuses the macOS driver the Accessibility permission, the check names the refusal and reads once more at once, and
# names it again when that read is not refused. Fails, naming the cause, when no window opens within 60 seconds (hidden
# UI), when the executable exits first or within those 5 seconds (early exit), when the page has not closed its splash
# by then (bad state), when the executable adds an entry to its error-log.txt in the app data folder or its output
# holds an error of the page before the check ends (late error), and when the system refuses the permission after the
# retry. Keeps the output of the executable and a screenshot under RUNNER_TEMP/desktop-start, named after the name
# argument, prints the output, the window titles last listed and the logged entries on a failure, and stops the
# executable and every process it started either way. On Linux it needs a display.
set -euo pipefail
title="Palworld Randomizer"
splash_closed="The splash closed."
page_error="Page error:"
limit=60
settle=5
# The exit code of mac_window_title.py when the system refuses it the Accessibility permission.
refused=3
os=$1
executable=$2
name=$3
here=$(dirname "$0")
source "$here/process_tree.sh"
logs="$RUNNER_TEMP/desktop-start"
mkdir -p "$logs"
output="$logs/$name.txt"

case "$os" in
    Windows) titles() { powershell -NoProfile -Command "(Get-Process).MainWindowTitle"; }
        app_data="$LOCALAPPDATA" ;;
    Linux) titles() { xwininfo -root -tree | awk '$1 ~ /^0x/ { print $1 }' | xargs -r -n 1 xwininfo -id |
        awk '/Window id:/ { name = $0 } /Map State: IsViewable/ { print name }'; }
        app_data="${XDG_DATA_HOME:-$HOME/.local/share}" ;;
    macOS) titles() { python3 -B "$here/platform-tests/mac_window_title.py" "$host"; }
        app_data="$HOME/Library/Application Support" ;;
esac

error_log="$app_data/Palworld-Randomizer/error-log.txt"
logged_before=0

if [[ -f "$error_log" ]]; then
    logged_before=$(wc -c < "$error_log")
fi

started=$SECONDS
"$executable" > "$output" 2>&1 &
host=$!
trap 'stop_tree "$host"' EXIT
listed=""
opened=""
settled=""
refusal=""
first_refusal=""
failures=()

while ((SECONDS - started < limit)); do
    sleep 1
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
        failures+=("The macOS driver could not read the desktop host's window, also after its one retry: $listed.")
        refusal="yes"
        break
    fi

    if grep -Fq "$title" <<< "$listed"; then
        echo "The desktop host opened its window after $((SECONDS - started)) seconds."
        opened="yes"
        break
    fi

    if ! kill -0 "$host" 2> /dev/null; then
        failures+=("Early exit: the desktop host exited after $((SECONDS - started)) seconds without opening a window.")
        break
    fi
done

if [[ -n "$opened" ]]; then
    sleep "$settle"

    if kill -0 "$host" 2> /dev/null; then
        settled="yes"
    else
        failures+=("Early exit: the desktop host exited within $settle seconds after it opened its window.")
    fi
elif [[ -z "$refusal" ]] && kill -0 "$host" 2> /dev/null; then
    failures+=("Hidden UI: the desktop host opened no visible window titled \"$title\" within $limit seconds.")
fi

bash "$here/screenshot.sh" "$logs/$name.png" || echo "::warning::No screenshot of $name."

if [[ -n "$settled" ]] && ! grep -Fq "$splash_closed" "$output"; then
    failures+=("Bad state: the page of the desktop host did not close its splash, so it drew no app.")
fi

entries=""

if [[ -f "$error_log" ]]; then
    entries=$(tail -c "+$((logged_before + 1))" "$error_log")
fi

if [[ -n "$entries" ]]; then
    failures+=("Late error: the desktop host logged errors in $error_log during its start.")
fi

if grep -Fq "$page_error" "$output"; then
    failures+=("Late error: the page of the desktop host logged errors to its console during its start.")
fi

if ((${#failures[@]} == 0)); then
    echo "The desktop host ran $settle more seconds, closed its splash and logged no error."
    exit 0
fi

for failure in "${failures[@]}"; do
    echo "::error::$failure"
done

echo "Output of the desktop host:"
cat "$output"
echo "Window titles last listed:"
echo "$listed"
echo "Errors the desktop host logged during its start:"
echo "${entries:-None.}"
exit 1
