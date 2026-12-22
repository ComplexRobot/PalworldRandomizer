# Diagnostic only. Usage: bash .github/checks/first_launch.sh <variant>. Launches the host for the first time on this machine, then twice again.
set -uo pipefail
exe=.publish/Photino/Windows/PalworldRandomizer.Photino.exe
folder="$(ls -d "/c/Program Files (x86)/Microsoft/EdgeWebView/Application/"[0-9]* | head -n 1)"
if [[ "$1" == files ]]; then
    du -sm "$folder"
    ls -lS "$folder" | head -n 12
    for file in msedge.dll icudtl.dat resources.pak msedgewebview2.exe EBWebView/x64/EmbeddedBrowserWebView.dll vk_swiftshader.dll; do
        started=$(date +%s%N)
        cat "$folder/$file" > /dev/null
        echo "cold read of $file: $(stat -c %s "$folder/$file") bytes in $((($(date +%s%N) - started) / 1000000)) ms"
    done
fi
typeperf "\\\\PhysicalDisk(_Total)\\\\Disk Read Bytes/sec" "\\\\PhysicalDisk(_Total)\\\\Disk Reads/sec" "\\\\PhysicalDisk(_Total)\\\\Avg. Disk sec/Read" "\\\\Processor(_Total)\\\\% Processor Time" -si 1 -sc 60 > disk.csv &
sleep 3
for run in 1 2 3; do
    export PHOTINO_TIMELINE="$PWD/timeline-$run.txt"
    echo "=== $1 run $run at $(date +%s%3N) $(date +%T)"
    PHOTINO_VARIANT="$1" "$exe" > "output-$run.txt" 2>&1 &
    host=$!
    if ((run == 1)); then sleep 35; else sleep 5; fi
    kill "$host"
    sleep 1
    grep -v -E "^(resource|navigation|paint|mark|measure)|answered|Pictures/Flags" "$PHOTINO_TIMELINE" | cut -c1-170
done
wait
cat disk.csv
