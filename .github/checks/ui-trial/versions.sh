# Usage: bash .github/checks/ui-trial/versions.sh <Python> <output folder> <target>... -- <version>...
# Runs trial.py for each target with each version, and fails at the end when one of them failed.
set -euo pipefail
python=$1
output=$2
shift 2
targets=()

while [[ "$1" != -- ]]; do
    targets+=("$1")
    shift
done

shift
failed=()

for target in "${targets[@]}"; do
    for version in "$@"; do
        echo "== $target with $version"

        if ! timeout 420 "$python" -B .github/checks/ui-trial/trial.py "$target" "$version" pages "$output"; then
            failed+=("$target with $version")
        fi
    done
done

if ((${#failed[@]} > 0)); then
    printf '::error::Checks failed in %s\n' "${failed[@]}"
    exit 1
fi
