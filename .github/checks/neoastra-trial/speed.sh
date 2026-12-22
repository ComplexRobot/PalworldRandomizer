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

status=0
"${speed[@]}" 10 "${hosts[@]}" || status=1
others=("Neo-two-files=$neo/two-files/PalworldRandomizer$EXTENSION"
    "Neo-compressed=$neo/inside-compressed/PalworldRandomizer$EXTENSION"
    "Neo-jit=$neo/inside-jit/PalworldRandomizer$EXTENSION"
    "Photino-compressed=$photino/inside-compressed/PalworldRandomizer.Photino$EXTENSION"
    "Photino-jit=$photino/inside-jit/PalworldRandomizer.Photino$EXTENSION")

if [[ "$RUNNER_OS" != macOS || -n "${DOTNET_ROOT:-}" ]]; then
    others+=("Neo-shared=$neo/shared/PalworldRandomizer$EXTENSION"
        "Photino-shared=$photino/$PROFILE/PalworldRandomizer.Photino$EXTENSION")
fi

"${speed[@]}" 5 "${others[@]}" || status=1

if [[ -f "$neo/native/PalworldRandomizer$EXTENSION" ]]; then
    "${speed[@]}" 5 "Neo-native=$neo/native/PalworldRandomizer$EXTENSION" ||
        echo "::warning::The form that is compiled ahead of time does not start."
fi

# On Linux the same host with each way of drawing that WebKitGTK and GTK can be told to take.
if [[ "$RUNNER_OS" == Linux ]]; then
    variants=()

    for setting in WEBKIT_DISABLE_DMABUF_RENDERER=1 WEBKIT_DISABLE_COMPOSITING_MODE=1 GSK_RENDERER=cairo GSK_RENDERER=gl; do
        printf '#!/bin/sh\nexport %s\nexec "%s"\n' "$setting" "$PWD/$neo/inside/PalworldRandomizer" > "$RUNNER_TEMP/$setting"
        chmod +x "$RUNNER_TEMP/$setting"
        variants+=("${setting//=/-}=$RUNNER_TEMP/$setting")
    done

    "${speed[@]}" 5 "Neo=$neo/inside/PalworldRandomizer" "${variants[@]}" || status=1
    "$1" -B .github/checks/neoastra-trial/start_trace.py "$neo/inside/PalworldRandomizer"
fi

exit "$status"
