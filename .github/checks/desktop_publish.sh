# Usage: bash .github/checks/desktop_publish.sh <Windows, Linux or macOS> [<first or again> [<folder for a copy>]]
# first publishes the desktop app with the publish profile of the system into .publish/<system>, and copies the app
# into the folder of the last argument, if any. Fails when .publish/<system> then holds anything but one file, the host,
# which carries the .NET program of the app. Fails on Windows when the file properties of the host name another version
# than Directory.Build.props. again then empties .publish/<system> and publishes the app again without a change. Fails
# when .publish/<system> then does not hold the one file again, or another one than the copy, if any, and when that
# compiles the Rust host again or does not run Cargo once. Does both without the second argument.
set -euo pipefail
publish=(dotnet publish PalworldRandomizer.Desktop -p:PublishProfile="$1")
ending=""

if [[ "$1" == Windows ]]; then
    ending=".exe"
fi

expected="PalworldRandomizer$ending"

# publish_first <system>
# Publishes the app and checks what the folder then holds, as first does.
publish_first() {
    "${publish[@]}"
    local files version properties shown
    files=$(ls -A ".publish/$1")
    echo "Published:"
    ls -l ".publish/$1"

    if [[ "$files" != "$expected" ]]; then
        echo "::error::The desktop app is not a single file: ${files//$'\n'/, }"
        exit 1
    fi

    if [[ "$1" == Windows ]]; then
        version=$(dotnet msbuild PalworldRandomizer.Desktop -getProperty:Version | tr -d '\r')
        properties="(Get-Item '.publish/$1/PalworldRandomizer$ending').VersionInfo"
        shown=$(powershell -NoProfile -Command "$properties.FileVersion, $properties.ProductVersion" | tr -d '\r')
        echo "The file properties of the host name the versions ${shown//$'\n'/ and }."

        if [[ -z "$version" || "$shown" != "$version"$'\n'"$version" ]]; then
            echo "::error::The file properties of the host do not name the version $version of Directory.Build.props."
            exit 1
        fi
    fi
}

# publish_again <system> [<folder with the copy>]
# Publishes the app again without a change and checks that this gives the same app and compiles nothing, as again does.
publish_again() {
    local unchanged
    rm -r ".publish/$1"
    unchanged=$("${publish[@]}")
    echo "$unchanged"

    if [[ "$(ls -A ".publish/$1")" != "$expected" ]]; then
        echo "::error::A publish without a change does not give the same single file."
        exit 1
    fi

    if [[ -n "${2:-}" ]] && ! cmp ".publish/$1/$expected" "$2/$expected"; then
        echo "::error::A publish without a change gives another app than the first publish."
        exit 1
    fi

    if grep -q 'Compiling ' <<< "$unchanged" || [[ $(grep -c 'Finished ' <<< "$unchanged") != 1 ]]; then
        echo "::error::A publish without a change compiled the desktop host again or did not run Cargo once."
        exit 1
    fi
}

case "${2:-both}" in
    first)
        publish_first "$1"

        if [[ -n "${3:-}" ]]; then
            cp -R ".publish/$1" "$3"
        fi
        ;;
    again) publish_again "$1" "${3:-}" ;;
    both)
        publish_first "$1"
        publish_again "$1"
        ;;
    *)
        echo "::error::The publish is first or again, not $2."
        exit 1
        ;;
esac
