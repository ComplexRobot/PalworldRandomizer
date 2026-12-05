# Fails on any whitespace formatting difference in the C# files of the solution, and in those of
# the check tools under .github/checks, which are in no solution. dotnet format adds a final
# newline after a top-level statement and its final newline rule removes it again, so the tools'
# files fail --verify-no-changes whatever they hold; they are formatted in place instead, must
# show no git diff, and are restored after. Also fails when a run checked no file or its file
# count cannot be read: a workspace that fails to load can leave nothing to check. At diagnostic
# verbosity the tool ends with "Formatted <changed> of <checked> files."
set -euo pipefail
failed=0
format() {
    local output status=0 checked
    output=$(dotnet format whitespace "$@" --verbosity diagnostic 2>&1) || status=$?
    echo "$output"
    checked=$(sed -nE 's/^[[:space:]]*Formatted [0-9]+ of ([0-9]+) files\.[[:space:]]*$/\1/p' <<< "$output")
    if [ "$status" -ne 0 ]; then
        echo "::error::dotnet format whitespace $* exited $status."
        failed=1
    fi
    if ! [[ "$checked" =~ ^[1-9][0-9]*$ ]]; then
        echo "::error::No single 'Formatted N of M files.' line with M above 0 from dotnet format whitespace $*."
        failed=1
    fi
}
format PalworldRandomizer.slnx --verify-no-changes
format .github/checks --folder
if ! git diff --exit-code -- .github/checks; then
    echo "::error::dotnet format changed the C# files under .github/checks."
    failed=1
fi
git checkout -- .github/checks
exit "$failed"
