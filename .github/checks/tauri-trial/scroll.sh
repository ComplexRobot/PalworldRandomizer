# Usage: bash .github/checks/tauri-trial/scroll.sh <xfwm4 or mutter>
# Prints the frame rates of scroll.py for the Tauri host and the bare Photino window in the session, under mutter also
# with a virtual monitor of 144 hertz.
set -euo pipefail
sizes=(1280x800)

if [[ "$1" == mutter ]]; then
    sizes+=(1280x800@144)
fi

for size in "${sizes[@]}"; do
    for host in .publish/Tauri/inside/PalworldRandomizer .publish/BareWindow/Linux/BareWindow; do
        echo "SCROLL $host on $1, $size"
        VIRTUAL_MONITOR="$size" bash .github/checks/platform-tests/linux_session.sh "$1" /usr/bin/python3 -B \
            .github/checks/tauri-trial/scroll.py "$host" || echo "::warning::Scroll: $host failed."
    done
done
