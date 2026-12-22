# Publishes the window of the UI trial and the desktop app of today for Windows, Linux and macOS, and packs them.
set -euo pipefail

for system in Windows Linux macOS; do
    dotnet publish .github/checks/ui-trial/host -p:PublishProfile="$system"
    dotnet publish PalworldRandomizer.Photino -p:PublishProfile="$system"
done

ls -l .publish/*/*
tar -cf hosts.tar .publish
