# Usage: xvfb-run -a bash .github/checks/gtk_start.sh
# Starts the GTK app that the job gtk-start published with the Linux publish profile and passes once a viewable window
# titled "Palworld Randomizer" is open. Fails when none opens within 60 seconds or the app exits first, and then also
# prints the window titles last listed. Prints the app's output either way, so that the log shows any warning of GTK
# or Pango, and stops the app either way. It needs a display, so run it under xvfb-run.
set -euo pipefail
title="Palworld Randomizer"
limit=60
output="$RUNNER_TEMP/gtk-start.txt"

# Prints the line of each viewable window that xwininfo lists, which holds the window's title.
titles() {
    xwininfo -root -tree | awk '$1 ~ /^0x/ { print $1 }' | xargs -r -n 1 xwininfo -id |
        awk '/Window id:/ { name = $0 } /Map State: IsViewable/ { print name }'
}

.publish/PalworldRandomizer.Linux/PalworldRandomizer.Linux > "$output" 2>&1 &
app=$!
trap 'kill "$app" 2> /dev/null || true' EXIT
listed=""
status=1

while ((SECONDS < limit)); do
    sleep 1
    listed=$(titles 2>&1 || true)

    if grep -Fq "$title" <<< "$listed"; then
        echo "The GTK app opened its window after $SECONDS seconds."
        status=0
        break
    fi

    if ! kill -0 "$app" 2> /dev/null; then
        echo "::error::The GTK app exited after $SECONDS seconds without opening a window."
        break
    fi
done

if ((status != 0)) && kill -0 "$app" 2> /dev/null; then
    echo "::error::The GTK app opened no window titled \"$title\" within $limit seconds."
fi
echo "Output of the GTK app:"
cat "$output"

if ((status != 0)); then
    echo "Window titles last listed:"
    echo "$listed"
fi
exit "$status"
