# Usage: bash .github/checks/tauri-trial/mutter_drag.sh <Python>
# Runs mutter_drag.py with the tiling at the screen's edges that GNOME turns on and Mutter alone leaves off.
set -uo pipefail
gsettings set org.gnome.mutter edge-tiling true
echo "Edge tiling: $(gsettings get org.gnome.mutter edge-tiling)"
"$1" -B .github/checks/tauri-trial/mutter_drag.py
