# Usage: bash .github/checks/tauri-trial/bundle_start.sh <Windows or Linux>
# Installs each bundle that bundle.sh made as a user does, lists the installed files and starts the installed app with
# desktop_start.sh. Fails, naming the bundle, when one does not install or start.
set -uo pipefail
status=0
tar -xf bundles.tar
ls -l bundles

# Starts the executable in the second argument, from the bundle in the first.
start() {
    local session=(bash .github/checks/platform-tests/linux_session.sh xfwm4)

    if [[ "$RUNNER_OS" == Windows ]]; then
        session=()
    fi

    if "${session[@]}" bash .github/checks/desktop_start.sh "$profile" "$2"; then
        echo "BUNDLE $1: started."
    else
        echo "::error::BUNDLE $1: did not start."
        status=1
    fi
}

profile=$1

if [[ "$1" == Windows ]]; then
    installer=$(ls bundles/*setup.exe)
    # The doubled slash keeps Git's Bash from taking the switch for a path.
    "$installer" //S || { echo "::error::BUNDLE nsis: did not install."; exit 1; }
    folder="$LOCALAPPDATA/Palworld Randomizer"
    ls -l "$folder"
    start nsis "$folder/PalworldRandomizer.exe"
else
    image=$(ls bundles/*.AppImage)
    chmod +x "$image"
    APPIMAGE_EXTRACT_AND_RUN=1 start appimage "./$image"
    sudo apt-get install --yes "./$(ls bundles/*.deb)" || { echo "::error::BUNDLE deb: did not install."; exit 1; }
    dpkg-deb --info bundles/*.deb
    dpkg --listfiles palworld-randomizer
    start deb /usr/bin/PalworldRandomizer
fi

exit "$status"
