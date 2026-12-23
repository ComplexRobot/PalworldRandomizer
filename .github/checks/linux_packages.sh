# Usage: bash .github/checks/linux_packages.sh <mirror list> <package>...
# Installs the packages of Ubuntu on a GitHub runner. The mirror list is the file from which apt takes its mirrors, one
# on each line, the first choice first.
# The Azure mirror sends the packages at under 100 kB/s at times, which takes up to 48 minutes for what takes 4 seconds
# at its usual speed. apt leaves a mirror that sends nothing for 15 seconds, but never one that is slow. So the
# download gets limit seconds from each mirror. When it does not end in that time or fails, the script takes the mirror
# off the list and starts again with the next one, and apt keeps the packages that already arrived. Fails, naming the
# last mirror, when no mirror is left. The installation itself loads nothing.
set -euo pipefail
mirrors="$1"
packages=("${@:2}")
limit=90
kill_after=10

# Runs apt-get with the arguments as root, and ends it after limit seconds.
limited_apt() {
    sudo timeout --kill-after="$kill_after" "$limit" apt-get "$@"
}

# Downloads the package lists, then the packages.
download() {
    limited_apt update && limited_apt install --yes --download-only "${packages[@]}"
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

sudo apt-get install --yes --no-download "${packages[@]}"
