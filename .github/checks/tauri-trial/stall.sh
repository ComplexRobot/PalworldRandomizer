# Usage: bash .github/checks/tauri-trial/stall.sh
# Prints what the main thread of the Tauri host does during its start on Linux, from stacks taken every 40 ms, and then
# the medians of the phases of five starts for each setting that could remove a stall. Judges nothing.
set -uo pipefail
host=.publish/Tauri/inside/PalworldRandomizer
"$host" > "$RUNNER_TEMP/stall.txt" 2>&1 &
process=$!

for number in $(seq 1 24); do
    echo "STACK $number at $(date +%s%3N)"
    sudo eu-stack -1 -n 14 -p "$process" 2> /dev/null | sed -n '2,15p'
    sleep .04
done

grep Phase "$RUNNER_TEMP/stall.txt"
kill "$process"
sleep 1

for setting in PLAIN=1 WEBKIT_DISABLE_DMABUF_RENDERER=1 WEBKIT_DISABLE_COMPOSITING_MODE=1 TRIAL_FAULT=software-page \
    TRIAL_FAULT=no-splash; do
    echo "SETTING $setting"
    env "$setting" /usr/bin/python3 -B .github/checks/tauri-trial/speed.py 5 "Tauri=$host" 2>&1 | grep MEDIAN
done
