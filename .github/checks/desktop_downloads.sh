# Usage: bash .github/checks/desktop_downloads.sh, on a runner of GitHub, with GH_TOKEN, which must be able to read the
# artifacts.
# Gets side by side what the publish of the desktop app needs: the packages of NuGet and npm, on Linux the build tools
# of WebKitGTK, the crates that an earlier run compiled, and the app of the base commit or an earlier one. Sets the
# outputs of base_app_download.sh and desktop_crates.sh. Ends each download after limit seconds, except that of the
# build tools, which linux_packages.sh limits itself. Prints the output of each in a group of its own. Fails after all
# have ended when the packages or the build tools are missing. When the download of the crates or the app fails, it only
# warns, because the job compiles whichever is missing.
set -euo pipefail
limit=240
kill_after=10
logs=$(mktemp -d)
names=()
processes=()

# Starts the command after the name, which has no slash, beside the others.
start() {
    "${@:2}" > "$logs/$1" 2>&1 &
    names+=("$1")
    processes+=("$!")
}

# Starts the command in the same way, and ends it after limit seconds.
start_limited() {
    start "$1" timeout --kill-after="$kill_after" "$limit" "${@:2}"
}

start_limited "crates of an earlier run" bash .github/checks/desktop_crates.sh download .build/crates
start_limited "app of an earlier commit" bash .github/checks/base_app_download.sh desktop-app .build/base-app
optional_count=${#names[@]}
start_limited "NuGet packages" dotnet restore PalworldRandomizer.Desktop -p:PublishProfile="$RUNNER_OS"
start_limited "npm packages" npm ci --prefix PalworldRandomizer.DomRenderer --ignore-scripts --no-audit --no-fund

if [[ "$RUNNER_OS" == Linux ]]; then
    start "build tools of WebKitGTK" bash .github/checks/linux_packages.sh /etc/apt/apt-mirrors.txt --only \
        libwebkit2gtk-4.1-dev
fi

result=0

for index in "${!names[@]}"; do
    name=${names[index]}
    status=0
    wait "${processes[index]}" || status=$?
    echo "::group::The $name, exit code $status"
    cat "$logs/$name"
    echo "::endgroup::"

    if ((status != 0 && index < optional_count)); then
        echo "::warning::The $name did not arrive, exit code $status, so this job compiles what is missing."
    elif ((status != 0)); then
        echo "::error::The $name did not arrive, exit code $status."
        result=1
    fi
done

exit "$result"
