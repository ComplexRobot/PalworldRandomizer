# Usage: bash .github/checks/desktop_start.sh <Windows, Linux or macOS> [executable]
# Starts the given executable, by default the desktop executable published with that profile, and passes once a window
# titled "Palworld Randomizer" is open, on Linux only once that window is viewable. Fails when none opens within 60
# seconds or the executable exits first, and then prints the executable's output and the window titles last listed.
# Stops the executable either way. On Linux it needs a display, so run it under xvfb-run.
set -euo pipefail
title="Palworld Randomizer"
limit=60
executable="${2:-.publish/$1/PalworldRandomizer.Desktop}"
output="$RUNNER_TEMP/desktop-start.txt"

case "$1" in
    Windows) titles() { powershell -NoProfile -Command "(Get-Process).MainWindowTitle"; } ;;
    Linux) titles() { xwininfo -root -tree | awk '$1 ~ /^0x/ { print $1 }' | xargs -r -n 1 xwininfo -id |
        awk '/Window id:/ { name = $0 } /Map State: IsViewable/ { print name }'; } ;;
    macOS) titles() { osascript -e 'tell application "System Events" to get name of every window of every process'; } ;;
esac

"$executable" > "$output" 2>&1 &
host=$!
trap 'kill "$host" 2> /dev/null || true' EXIT
listed=""

while ((SECONDS < limit)); do
    sleep 1
    listed=$(titles 2>&1 || true)

    if grep -Fq "$title" <<< "$listed"; then
        echo "The desktop host opened its window after $SECONDS seconds."
        exit 0
    fi

    if ! kill -0 "$host" 2> /dev/null; then
        echo "::error::The desktop host exited after $SECONDS seconds without opening a window."
        break
    fi
done

if kill -0 "$host" 2> /dev/null; then
    echo "::error::The desktop host opened no window titled \"$title\" within $limit seconds."
fi
echo "Output of the desktop host:"
cat "$output"
echo "Window titles last listed:"
echo "$listed"
exit 1
