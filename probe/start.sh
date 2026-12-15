# Usage: bash probe/start.sh <Windows or Linux> <executable> <folder for pictures>
# Throwaway trial for issue 160. Waits for a window titled "Palworld Randomizer" the way
# .github/checks/desktop_start.sh does, prints the titles, takes a picture, hovers the probe's
# button when the probe reported its place, and takes a second picture.
set -euo pipefail
title="Palworld Randomizer"
output="$RUNNER_TEMP/probe-output.txt"
mkdir -p "$3"

case "$1" in
    Windows)
        titles() { powershell -NoProfile -Command "(Get-Process).MainWindowTitle"; }
        picture() { powershell -NoProfile -File probe/picture.ps1 "$1"; }
        hover() { powershell -NoProfile -File probe/hover.ps1 "$1" "$2" "${3:-}"; }
        point() { cat "$RUNNER_TEMP/hover-point.txt" 2> /dev/null || true; } ;;
    Linux)
        titles() { xwininfo -root -tree | awk '$1 ~ /^0x/ { print $1 }' | xargs -r -n 1 xwininfo -id |
            awk '/Window id:/ { name = $0 } /Map State: IsViewable/ { print name }'; }
        picture() { import -window root "$1"; }
        hover() { xdotool mousemove --sync "$1" "$2"; [[ -z "${3:-}" ]] || xdotool "mouse$3" 1; }
        point() { awk '/^HOVER-POINT/ { print $2, $3 }' "$output"; } ;;
esac

"$2" > "$output" 2>&1 &
host=$!
trap 'kill "$host" 2> /dev/null || true' EXIT

for ((i = 1; i <= 60; i++)); do
    sleep 1
    listed=$(titles 2>&1 || true)
    if grep -Fq "$title" <<< "$listed"; then
        echo "Window titled \"$title\" after $i seconds. Titles listed:"
        grep -F "$title" <<< "$listed"
        sleep 4
        picture "$3/window.png"
        read -r x y <<< "$(point)" || true
        if [[ -n "${x:-}" ]]; then
            echo "Hovering at $x $y"
            hover "$x" "$y"
            sleep 2
            picture "$3/window-hover.png"
            hover "$x" "$y" down
            sleep 1
            picture "$3/window-pressed.png"
            hover "$x" "$y" up
        fi
        echo "Output of the probe:"
        cat "$output"
        exit 0
    fi
    if ! kill -0 "$host" 2> /dev/null; then
        echo "::error::The probe exited after $i seconds without a window."
        break
    fi
done

echo "No window titled \"$title\". Titles last listed:"
echo "$listed"
echo "Output of the probe:"
cat "$output"
picture "$3/no-window.png" || true
exit 1
