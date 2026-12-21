# Usage: bash .github/checks/package_record.sh <folder>
# Prints what a published desktop package holds: its size, its number of files, its twenty largest files and the version
# file of Electron's runtime where the package has one. Writes the list of its files with their sizes in bytes to
# RUNNER_TEMP/desktop-start/package-files.txt.
set -euo pipefail
logs="$RUNNER_TEMP/desktop-start"
mkdir -p "$logs"
echo "Size of $1: $(du -sk "$1" | cut -f 1) KiB in $(find "$1" -type f | wc -l) files."
find "$1" -type f -exec wc -c {} + | grep -v ' total$' | sort -n -r > "$logs/package-files.txt"
echo "The largest files, in bytes:"
head -n 20 "$logs/package-files.txt"
find "$1" -maxdepth 3 -name version -type f -exec sh -c 'echo "Electron runtime version: $(cat "$1")"' _ {} \;
