# Usage: bash .github/checks/desktop_publish.sh <Windows, Linux or macOS>
# Publishes the desktop app with the publish profile of the system into .publish/Tauri/<system>. Fails when that folder
# then holds anything but two files, the host and the app's process, which the host starts. Fails on Windows when the
# file properties of the host name another version than Directory.Build.props. Then publishes the app again without a
# change, and fails when that compiles the Rust host again.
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

if [[ "$1" == Windows ]]; then
    version=$(dotnet msbuild PalworldRandomizer.AppProcess -getProperty:Version | tr -d '\r')
    properties="(Get-Item '.publish/Tauri/$1/PalworldRandomizer$ending').VersionInfo"
    shown=$(powershell -NoProfile -Command "$properties.FileVersion, $properties.ProductVersion" | tr -d '\r')
    echo "The file properties of the host name the versions ${shown//$'\n'/ and }."

    if [[ -z "$version" || "$shown" != "$version"$'\n'"$version" ]]; then
        echo "::error::The file properties of the host do not name the version $version of Directory.Build.props."
        exit 1
    fi
fi

unchanged=$("${publish[@]}")
echo "$unchanged"

if grep -q 'Compiling ' <<< "$unchanged" || ! grep -q 'Finished ' <<< "$unchanged"; then
    echo "::error::A publish without a change compiled the desktop host again or did not run Cargo."
    exit 1
fi
