# Usage: bash .github/checks/desktop_downloads.sh, on a runner of GitHub, with GH_TOKEN, which must be able to read the
# artifacts.
# Gets side by side what the publish of the desktop app needs: the packages of NuGet and npm, on Linux the build tools
# of WebKitGTK, the crates, and the app of the base commit or an earlier one. Takes the crates that an earlier run
# compiled, and downloads them from crates.io when those do not arrive. Sets the outputs of base_app_download.sh and
# desktop_crates.sh. Ends each download after a time limit: linux_packages.sh and download.sh have their own, and limit
# seconds are that of the others. Fails after all have ended when the build tools are missing or when download.sh
# fails for the packages or the crates. When the download of the compiled crates or the app fails, it only warns,
# because the job compiles whichever is missing.
set -euo pipefail
source .github/checks/parallel_downloads.sh
limit=240
kill_after=10

# Runs the command and ends it after limit seconds. Warns when it fails.
try_download() {
    if ! timeout --kill-after="$kill_after" "$limit" "$@"; then
        echo "::warning::This download failed, so this job compiles what is missing: $*"
        return 1
    fi
}

# Gets the crates that an earlier run compiled. Without them, which desktop_crates.sh passes too, downloads the crates.
# What the earlier run packed is complete, because its name has the hash of Cargo.lock.
get_crates() {
    if ! try_download bash .github/checks/desktop_crates.sh download .build/crates ||
        ! compgen -G ".build/crates/*/crates.tar.zst"; then
        fetch_crates
    fi
}

# Gets the app of the base commit or an earlier one. The job publishes that of the base commit when it is missing.
get_base_app() {
    try_download bash .github/checks/base_app_download.sh desktop-app .build/base-app || true
}

start "crates" get_crates
start "app of an earlier commit" get_base_app
start_packages PalworldRandomizer.Desktop -p:PublishProfile="$RUNNER_OS"

if [[ "$RUNNER_OS" == Linux ]]; then
    start "build tools of WebKitGTK" bash .github/checks/linux_packages.sh /etc/apt/apt-mirrors.txt --only \
        libwebkit2gtk-4.1-dev
fi

end_downloads
