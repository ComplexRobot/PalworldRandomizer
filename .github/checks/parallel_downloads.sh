# Sourced by the scripts that run several downloads of a job side by side, with the renderer as its npm project and the
# desktop host as its crate. Such a script starts each one and then calls end_downloads.
source .github/checks/npm_folder.sh
logs=$(mktemp -d)
names=()
processes=()

# Starts the command after the name, which has no slash, beside the others.
start() {
    "${@:2}" > "$logs/$1" 2>&1 &
    names+=("$1")
    processes+=("$!")
}

# Starts the downloads of the NuGet packages, for which dotnet restore gets the arguments, and of the npm packages.
start_packages() {
    start "NuGet packages" bash .github/checks/download.sh dotnet restore "$@"
    start "npm packages" bash .github/checks/download.sh npm ci --prefix "$renderer" --ignore-scripts --no-audit \
        --no-fund
}

# Downloads the crates that the desktop host needs on this system and that Cargo does not have yet.
fetch_crates() {
    bash .github/checks/download.sh env -C PalworldRandomizer.Desktop cargo fetch --locked \
        --target "$(rustc --print host-tuple)"
}

# Waits for all downloads and prints the output of each in a group of its own. Fails after all have ended when one
# failed.
end_downloads() {
    local result=0 index status

    for index in "${!names[@]}"; do
        status=0
        wait "${processes[index]}" || status=$?
        echo "::group::The ${names[index]}, exit code $status"
        cat "$logs/${names[index]}"
        echo "::endgroup::"

        if ((status != 0)); then
            echo "::error::The ${names[index]} did not arrive, exit code $status."
            result=1
        fi
    done

    return "$result"
}
