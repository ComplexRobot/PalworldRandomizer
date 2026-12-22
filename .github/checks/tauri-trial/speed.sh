# Usage: bash .github/checks/tauri-trial/speed.sh <Python> [true]
# Measures the starts of the Tauri and the Photino host with .NET inside, the Tauri host first unless the second
# argument is true, and then those of the other forms.
set -euo pipefail
tauri="Tauri=.publish/Tauri/inside/PalworldRandomizer$EXTENSION"
photino="Photino=.publish/Photino/inside/PalworldRandomizer.Photino$EXTENSION"

if [[ "${2:-}" == true ]]; then
    "$1" -B .github/checks/tauri-trial/speed.py 10 "$photino" "$tauri"
else
    "$1" -B .github/checks/tauri-trial/speed.py 10 "$tauri" "$photino"
fi

"$1" -B .github/checks/tauri-trial/speed.py 5 \
    "Tauri-compressed=.publish/Tauri/inside-compressed/PalworldRandomizer$EXTENSION" \
    "Tauri-one-file=.publish/Tauri/one-file-inside/PalworldRandomizer$EXTENSION" \
    "Tauri-one-file-compressed=.publish/Tauri/one-file-inside-compressed/PalworldRandomizer$EXTENSION" \
    "Photino-compressed=.publish/Photino/inside-compressed/PalworldRandomizer.Photino$EXTENSION"
