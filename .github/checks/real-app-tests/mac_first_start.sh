# Usage: bash .github/checks/real-app-tests/mac_first_start.sh <folder with the app>
# Starts the desktop app for macOS once with a folder of the user of its own, waits until its .NET program answered, and
# ends it. macOS checks and loads a new program at its first start, which takes some seconds more than each later one.
set -euo pipefail
program=$1/PalworldRandomizer
home=$(mktemp -d)
# An artifact of GitHub loses the right to run.
chmod +x "$program"
HOME=$home CFFIXED_USER_HOME=$home "$program" > "$home/output.txt" 2>&1 &
app=$!

# The time limit of the step ends a wait for an app that never answers.
until grep -q '^Phase AppAnswered' "$home/output.txt"; do
    if ! kill -0 "$app"; then
        cat "$home/output.txt"
        exit 1
    fi

    sleep 0.1
done

kill -KILL "$app"
wait "$app" || true