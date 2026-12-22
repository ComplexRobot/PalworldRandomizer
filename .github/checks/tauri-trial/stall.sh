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

    echo "HOST $host"
    grep Phase "$RUNNER_TEMP/stall.txt"
    kill "$process"
    grep -lE "driCreateContext|libgallium" "$RUNNER_TEMP"/stack-* | while read -r stack; do
        echo "GRAPHICS at $(sed -n 1p "$stack")"
    done
    stack=$(grep -lE "driCreateContext" "$RUNNER_TEMP"/stack-* | sed -n 1p)

    if [[ -n "$stack" ]]; then
        grep "^#" "$stack" | grep -vE "libgallium|libLLVM" | cut -c1-200 | sed 's/^/CALLER /'
    fi

    sleep 1
done
