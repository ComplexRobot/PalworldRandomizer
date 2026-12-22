# Usage: bash .github/checks/desktop_publish.sh <Windows, Linux or macOS>
# Publishes the desktop app with the publish profile of the system into .publish/Tauri/<system>. Fails when that folder
# then holds anything but two files, the host and the app's process, which the host starts. Then publishes it again
# without a change, and fails when that compiles the Rust host again.
set -euo pipefail
publish=(dotnet publish PalworldRandomizer.AppProcess -p:PublishProfile="$1")
"${publish[@]}"
ending=""

if [[ "$1" == Windows ]]; then
    ending=".exe"
fi

expected=$(printf '%s\n' "PalworldRandomizer$ending" "PalworldRandomizer.AppProcess$ending" | LC_ALL=C sort)
files=$(LC_ALL=C ls -A ".publish/Tauri/$1")
echo "Published:"
ls -l ".publish/Tauri/$1"

if [[ "$files" != "$expected" ]]; then
    echo "::error::The desktop app is not the host with the app's process alone: ${files//$'\n'/, }"
    exit 1
fi

unchanged=$("${publish[@]}")
echo "$unchanged"

if grep -q 'Compiling ' <<< "$unchanged" || ! grep -q 'Finished ' <<< "$unchanged"; then
    echo "::error::A publish without a change compiled the desktop host again or did not run Cargo."
    exit 1
fi
