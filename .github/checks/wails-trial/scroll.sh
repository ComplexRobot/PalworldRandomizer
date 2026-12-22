# Usage: bash .github/checks/wails-trial/scroll.sh <xfwm4 or mutter>
# Measures how many frames a second the Wails host with GTK 4, the one with GTK 3 and the Photino host draw of a page
# with 10,000 rows. Under mutter also on a screen of 144 Hz, there as X11 windows and as Wayland windows.
set -uo pipefail
status=0
hosts=("GTK4=.publish/Wails/inside/PalworldRandomizer" "GTK3=.publish/Wails/gtk3/PalworldRandomizer"
    "Photino=.publish/RowsWindow/Linux/RowsWindow")
measure=(bash .github/checks/platform-tests/linux_session.sh "$1")
scroll=(/usr/bin/python3 -B .github/checks/wails-trial/scroll.py "${hosts[@]}")
echo "On the session's usual screen:"
"${measure[@]}" "${scroll[@]}" || status=1

if [[ "$1" == mutter ]]; then
    echo "On a screen of 144 Hz:"
    MONITOR=1280x800@144 "${measure[@]}" "${scroll[@]}" || status=1
    echo "On a screen of 144 Hz, as Wayland windows:"
    MONITOR=1280x800@144 "${measure[@]}" env GDK_BACKEND=wayland "${scroll[@]}" || status=1
fi

exit "$status"
