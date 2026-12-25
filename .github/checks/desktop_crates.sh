# Usage: bash .github/checks/desktop_crates.sh <download or pack>, on a runner of GitHub, with GH_TOKEN for download,
# which must be able to read the artifacts.
# Hands the crates of the desktop host and what Cargo made of them from one run to the runs of all pull requests, for
# which GitHub's cache does not serve, because it gives what one pull request saved to no other. pack packs them into
# .build/crates, which the job uploads. download unpacks them from the newest run that has them, and sets the outputs
# name, that of the artifact, and found to yes after the download. The name holds the version of the runner's image,
# which brings Rust and the libraries of the system, and the hash of Cargo.toml and Cargo.lock. tar keeps the times of
# the files, by which Cargo tells that nothing has changed. Passes without an artifact.
set -euo pipefail
folder=.build/crates
archive="$folder/crates.tar.zst"
compiled=.build/Release/PalworldRandomizer.AppProcess/obj/cargo

pack() {
    mkdir -p "$folder"
    tar -cP ~/.cargo/registry "$compiled" | zstd -T0 -q -o "$archive"
    ls -l "$folder"
}

download() {
    local manifests name run
    manifests=$(git ls-tree HEAD PalworldRandomizer.Tauri/Cargo.toml PalworldRandomizer.Tauri/Cargo.lock)
    name="desktop-crates-$ImageOS-$ImageVersion-$(git hash-object --stdin <<< "$manifests")"
    echo "name=$name" >> "$GITHUB_OUTPUT"
    run=$(bash "$(dirname "$0")/artifact_run.sh" "$name")

    if [[ -z "$run" ]]; then
        echo "No run holds the crates as $name."
        exit
    fi

    gh run download "$run" --repo "$GITHUB_REPOSITORY" --name "$name" --dir "$folder"
    zstd -dc "$archive" | tar -xP
    echo "found=yes" >> "$GITHUB_OUTPUT"
    echo "Took the crates $name from run $run."
}

case "$1" in
    download) download ;;
    pack) pack ;;
    *)
        echo "::error::Usage: bash .github/checks/desktop_crates.sh <download or pack>"
        exit 1
        ;;
esac
