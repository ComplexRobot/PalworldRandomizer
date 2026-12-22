# Usage: bash .github/checks/neoastra-trial/speed.sh <Python> [true]
# Measures the starts of the NeoAstra and the Photino host with .NET inside, the NeoAstra host first unless the second
# argument is true, and then those of the other forms.
set -euo pipefail
speed=("$1" -B .github/checks/neoastra-trial/speed.py)
neo=.publish/NeoHost
photino=.publish/Photino
hosts=("Neo=$neo/inside/PalworldRandomizer$EXTENSION" "Photino=$photino/inside/PalworldRandomizer.Photino$EXTENSION")

if [[ "${2:-}" == true ]]; then
    hosts=("${hosts[1]}" "${hosts[0]}")
fi

"${speed[@]}" 10 "${hosts[@]}"
others=("Neo-two-files=$neo/two-files/PalworldRandomizer$EXTENSION"
    "Neo-compressed=$neo/inside-compressed/PalworldRandomizer$EXTENSION"
    "Neo-jit=$neo/inside-jit/PalworldRandomizer$EXTENSION"
    "Photino-compressed=$photino/inside-compressed/PalworldRandomizer.Photino$EXTENSION"
    "Photino-jit=$photino/inside-jit/PalworldRandomizer.Photino$EXTENSION")

if [[ -f "$neo/native/PalworldRandomizer$EXTENSION" ]]; then
    others=("Neo-native=$neo/native/PalworldRandomizer$EXTENSION" "${others[@]}")
fi

if [[ "$RUNNER_OS" != macOS || -n "${DOTNET_ROOT:-}" ]]; then
    others+=("Neo-shared=$neo/shared/PalworldRandomizer$EXTENSION"
        "Photino-shared=$photino/$PROFILE/PalworldRandomizer.Photino$EXTENSION")
fi

"${speed[@]}" 5 "${others[@]}"
