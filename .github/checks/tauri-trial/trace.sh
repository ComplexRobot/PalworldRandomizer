# Usage: bash .github/checks/tauri-trial/trace.sh
# Starts each host three times and then once under strace, whose output goes to the folder traces with that of the host.
set -uo pipefail
mkdir -p traces

for host in Tauri/inside/PalworldRandomizer Photino/inside/PalworldRandomizer.Photino; do
    name=${host%%/*}

    for number in 1 2 3 4; do
        tracer=()

        if ((number == 4)); then
            tracer=(strace -f -ttt -s 160 -o "traces/$name.strace")
        fi

        "${tracer[@]}" ".publish/$host" > "traces/$name.txt" 2>&1 &
        sleep 6
        pkill -f "publish/$host"
        sleep 1
    done

    grep Phase "traces/$name.txt"
done
