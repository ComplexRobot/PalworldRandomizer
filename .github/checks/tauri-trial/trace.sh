# Usage: bash .github/checks/tauri-trial/trace.sh
# Drags an edge of a plain GTK window and those of the Tauri host with the pointer of Mutter, the host once with the
# resize that starts at the press and once with that of the page's message, and prints the host's window hints.
set -uo pipefail
python=/usr/bin/python3
"$python" -B .github/checks/tauri-trial/edge_control.py
"$DESKTOP_APP" > /dev/null 2>&1 &
sleep 5
xprop -name "Palworld Randomizer" WM_NORMAL_HINTS _MOTIF_WM_HINTS _NET_WM_ALLOWED_ACTIONS _NET_WM_STATE \
    _GTK_FRAME_EXTENTS _NET_FRAME_EXTENTS
kill %1
sleep 1

gsettings set org.gnome.mutter edge-tiling true

for fault in none none none page-edges; do
    echo "PLANTED $fault"
    TRIAL_FAULT=$fault "$python" -B .github/checks/tauri-trial/mutter_drag.py
done

true
