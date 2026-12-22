# Usage: bash .github/checks/tauri-trial/stall.sh
# Prints who has the main thread of each host create a graphics context during the start on Linux: of the stacks taken
# every 40 ms, the one deepest in Mesa, from the first frame outside of Mesa and LLVM. Judges nothing.
set -uo pipefail

for host in .publish/Tauri/inside/PalworldRandomizer .publish/Photino/inside/PalworldRandomizer.Photino; do
    "$host" > "$RUNNER_TEMP/stall.txt" 2>&1 &
    process=$!
    rm -f "$RUNNER_TEMP"/stack-*

    for number in $(seq 1 30); do
        date +%s%3N > "$RUNNER_TEMP/stack-$number"
        sudo eu-stack -1 -m -n 90 -p "$process" >> "$RUNNER_TEMP/stack-$number" 2> /dev/null
        sleep .04
    done

    sudo cat "/proc/$process/maps" > "$RUNNER_TEMP/maps"
    echo "HOST $host"
    grep Phase "$RUNNER_TEMP/stall.txt"
    kill "$process"
    grep -lE "driCreateContext|libgallium" "$RUNNER_TEMP"/stack-* | while read -r stack; do
        echo "GRAPHICS at $(sed -n 1p "$stack")"
    done
    stack=$(grep -lE "driCreateContext" "$RUNNER_TEMP"/stack-* | sed -n 1p)

    if [[ -n "$stack" ]]; then
        library=$(ldconfig -p | awk '/libwebkit2gtk-4.1.so.0/ { print $NF; exit }')
        base=$(awk '/libwebkit2gtk/ { split($1, range, "-"); print range[1]; exit }' "$RUNNER_TEMP/maps")
        grep libwebkit2gtk "$stack" | awk '{ print $2 }' | while read -r address; do
            printf '0x%x\n' $((address - 0x$base))
        done > "$RUNNER_TEMP/addresses"
        echo "Names of the frames in WebKitGTK, from the debug symbols of Ubuntu:"
        DEBUGINFOD_URLS=https://debuginfod.ubuntu.com DEBUGINFOD_TIMEOUT=300 timeout 420 \
            eu-addr2line -f -C -s -e "$library" < "$RUNNER_TEMP/addresses" | sed 's/^/CALLER /' | cut -c1-200
    fi

    sleep 1
done
