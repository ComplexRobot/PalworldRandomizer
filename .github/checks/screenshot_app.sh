# Usage: bash .github/checks/screenshot_app.sh <executable> <name>
# Starts the executable, waits SECONDS seconds for its window, saves a screenshot of the screen as <name>.png under
# RUNNER_TEMP/desktop-start with the executable's output beside it as <name>.txt, and stops the executable and every
# process it started. Fails when the executable exits before the screenshot. On Linux it needs a display.
set -euo pipefail
seconds=15
here=$(dirname "$0")
source "$here/process_tree.sh"
logs="$RUNNER_TEMP/desktop-start"
mkdir -p "$logs"
"$1" > "$logs/$2.txt" 2>&1 &
app=$!
trap 'stop_tree "$app"' EXIT
sleep "$seconds"

if ! kill -0 "$app" 2> /dev/null; then
    echo "::error::$1 exited within $seconds seconds. Its output:"
    cat "$logs/$2.txt"
    exit 1
fi

bash "$here/screenshot.sh" "$logs/$2.png"
echo "Saved the screenshot $2.png of $1."
