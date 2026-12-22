# Usage: bash .github/checks/tauri-trial/stall.sh
# Prints the phases of six starts of the Tauri host for each moment from which GTK draws the page. Judges nothing.
set -uo pipefail

for setting in none draw-at-shown early-draw none draw-at-shown early-draw; do
    for number in 1 2 3; do
        TRIAL_FAULT=$setting "$DESKTOP_APP" > "$RUNNER_TEMP/stall.txt" 2>&1 &
        process=$!
        sleep 4
        kill "$process"
        awk -v setting="$setting" '/^Phase/ { if (!first) first = $3; line = line " " $2 " " $3 - first }
            END { print "SETTING " setting ":" line }' "$RUNNER_TEMP/stall.txt"
        sleep .5
    done
done
