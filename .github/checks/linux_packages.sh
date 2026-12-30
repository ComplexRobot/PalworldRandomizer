# Usage: bash .github/checks/linux_packages.sh <mirror list> [--only] <package>...
# Installs the packages of Ubuntu on a GitHub runner, with those that every job with a desktop session needs: the tools
# of the session with xfwm4, the libraries of the driver and the build tools of PyGObject. With --only, installs the
# given packages alone, without those that they recommend. The mirror list is the file from which apt takes its mirrors,
# one on each line, the first choice first.
# The Azure mirror sends the packages at under 100 kB/s at times, which takes up to 48 minutes for what takes 4 seconds
# at its usual speed. apt leaves a mirror that sends nothing for 15 seconds, but never one that is slow. So the
# download gets limit seconds from each mirror. When it does not end in that time or fails, the script takes the mirror
# off the list and starts again with the next one, and apt keeps the packages that already arrived. Fails, naming the
# last mirror, when no mirror is left. The installation itself loads nothing and gets install_limit seconds. So the
# script takes up to 2 * (limit + kill_after) seconds for each mirror and install_limit + kill_after seconds on top, and
# the steps of tests.yml that call it need a time limit above that.
set -euo pipefail
mirrors="$1"

if [ "$2" = --only ]; then
    packages=(--no-install-recommends "${@:3}")
else
    packages=(x11-utils xfwm4 xfconf python3-xlib gir1.2-atspi-2.0 at-spi2-core libgirepository-2.0-dev libcairo2-dev
        python3-dev "${@:2}")
fi

limit=90
install_limit=300
kill_after=10

# Runs apt-get as root with the arguments after the first, and ends it after as many seconds as the first says.
limited_apt() {
    sudo timeout --kill-after="$kill_after" "$1" apt-get "${@:2}"
}

# Downloads the package lists, then the packages.
download() {
    limited_apt "$limit" update && limited_apt "$limit" install --yes --download-only "${packages[@]}"
}

until download; do
    failed=$(head -n 1 "$mirrors")

    if (($(grep -c . "$mirrors") < 2)); then
        echo "::error::The packages did not arrive within $limit seconds from the last mirror either: $failed"
        exit 1
    fi

    echo "::warning::The packages did not arrive within $limit seconds, so the next mirror follows $failed"
    sudo sed -i 1d "$mirrors"
done

if ! limited_apt "$install_limit" install --yes --no-download "${packages[@]}"; then
    echo "::error::The installation of the packages failed or took over $install_limit seconds."
    exit 1
fi
