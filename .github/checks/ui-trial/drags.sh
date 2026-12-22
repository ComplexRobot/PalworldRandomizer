# Usage: bash .github/checks/ui-trial/drags.sh <Python> <output folder> <count> <target>...
# Runs drags.py for each target with each docking library, and fails when a drag was lost.
set -euo pipefail
python=$1
output=$2
count=$3
shift 3
status=0

for target in "$@"; do
    for version in react-flex react-dockview; do
        timeout 600 "$python" -B .github/checks/ui-trial/drags.py "$target" "$version" pages "$output" "$count" ||
            status=1
    done
done

exit "$status"
