# Usage: bash .github/checks/desktop_publish.sh <Windows, Linux or macOS>
# Publishes the desktop app as a single file, with the publish profile of the system, into .publish/Photino/<system>.
# Fails when that folder then holds another file than the executable.
set -euo pipefail
dotnet publish PalworldRandomizer.Photino -p:PublishProfile="$1"
files=$(ls -A ".publish/Photino/$1")
echo "Published:"
ls -l ".publish/Photino/$1"

if [[ "$files" != "PalworldRandomizer.Photino" && "$files" != "PalworldRandomizer.Photino.exe" ]]; then
    echo "::error::The desktop app is not a single file: ${files//$'\n'/, }"
    exit 1
fi
