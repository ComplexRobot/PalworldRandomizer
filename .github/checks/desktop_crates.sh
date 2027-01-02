# Usage: bash .github/checks/desktop_crates.sh <download or pack> <folder>, on a runner of GitHub, with GH_TOKEN for
# download, which must be able to read the artifacts.
# Hands the crates of the desktop host, on the shared Mac those of the native part of its tests too, and what Cargo made
# of them from one run to the runs of all pull requests, for which GitHub's cache does not serve, because it gives what
# one pull request saved to no other. pack packs them into
# <folder>/<name>, which the job uploads. download unpacks what is there, as on a Mac that tested another pull request
# before, or else gets it from the newest run that has it. It sets the outputs crates, the name, and crates-found to yes
# after it unpacked them while a run has them. The name holds the version of the runner's image, which brings Rust, and
# the hash of Cargo.toml and Cargo.lock of both. tar keeps the times of the files, by which Cargo tells that nothing
# has changed. Passes without an artifact. Ends a download or an unpacking as time_limit.sh says. An unpacking that
# fails leaves no crate behind, because Cargo would take one that was unpacked in part for a whole one.
set -euo pipefail
source "$(dirname "$0")/time_limit.sh"
folder=$2
compiled=$(< "$(dirname "$0")/CargoFolder.txt")
lint_crates=$(< "$(dirname "$0")/LintCratesFolder.txt")
native=.github/checks/real-app-tests/native
manifests=$(git ls-tree HEAD PalworldRandomizer.Desktop/Cargo.{toml,lock} "$native"/Cargo.{toml,lock})
name="desktop-crates-$ImageOS-$ImageVersion-$(git hash-object --stdin <<< "$manifests")"
crates="$folder/$name"
archive="$crates/crates.tar.zst"

pack() {
    mkdir -p "$crates"

    # On the shared Mac, Clippy works in a copy of the crates, where it adds what it makes of them.
    if [[ -d "$lint_crates/release" ]]; then
        rsync -a --ignore-existing "$lint_crates/release/" "$compiled/release/"
    fi

    tar -cP ~/.cargo/registry "$compiled" | zstd -T0 -q -f -o "$folder/new"
    mv "$folder/new" "$archive"
    ls -l "$crates"
}

download() {
    local run
    echo "crates=$name" >> "$GITHUB_OUTPUT"
    run=$(limited bash "$(dirname "$0")/artifact_run.sh" "$name")

    if [[ -n "$run" && ! -f "$archive" ]]; then
        # The archive gets its place only when all of it is there, so that no later head takes a part for the whole.
        rm -rf "$folder/part" "$crates"
        limited gh run download "$run" --repo "$GITHUB_REPOSITORY" --name "$name" --dir "$folder/part"
        mv "$folder/part" "$crates"
    fi

    if [[ ! -f "$archive" ]]; then
        echo "No run holds the crates as $name."
        exit
    fi

    if ! limited bash -o pipefail -c 'zstd -dc "$1" | tar -xP' bash "$archive"; then
        rm -rf ~/.cargo/registry "$compiled" "$crates"
        echo "::error::The crates $name are damaged or took too long to unpack."
        exit 1
    fi

    if [[ -n "$run" ]]; then
        echo "crates-found=yes" >> "$GITHUB_OUTPUT"
    fi

    echo "Took the crates $name, which run ${run:-none} holds."
}

case "$1" in
    download) download ;;
    pack) pack ;;
    *)
        echo "::error::Usage: bash .github/checks/desktop_crates.sh <download or pack> <folder>"
        exit 1
        ;;
esac
