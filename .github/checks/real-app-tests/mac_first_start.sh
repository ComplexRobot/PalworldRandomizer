# Usage: bash .github/checks/real-app-tests/mac_first_start.sh <folder with the app>
# Starts the desktop app for macOS once with a folder of the user of its own, waits until its .NET program answered, and
# ends it. macOS checks and loads a new program at its first start, which takes some seconds more than each later one.
# Passes also when the app does not answer within wait_seconds or ends, and then says so in the summary of the run. The
# tests tell what is wrong with such an app, while a failure here would count as one of the machine.
set -euo pipefail
wait_seconds=60
home=$(mktemp -d)
output=$home/output.txt
HOME=$home CFFIXED_USER_HOME=$home "$1/PalworldRandomizer" > "$output" 2>&1 &
app=$!
end=$((SECONDS + wait_seconds))

until grep -q '^Phase AppAnswered' "$output"; do
    if ! kill -0 "$app" || ((SECONDS > end)); then
        echo "The first start of the app on the Mac, before its tests, did not get an answer of the .NET program." |
            tee -a "$GITHUB_STEP_SUMMARY"
        cat "$output"
        break
    fi

    sleep 0.1
done

# The app may have ended by itself.
kill -KILL "$app" || true
wait "$app" || true
rm -rf "$home"