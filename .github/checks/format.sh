# Fails on any whitespace formatting difference, and when the tool checked no file or its file
# count cannot be read: a workspace that fails to load can leave nothing to check. At
# diagnostic verbosity the tool ends with "Formatted <changed> of <checked> files."
set -euo pipefail
tmp=$(cygpath -u "$RUNNER_TEMP")
status=0
dotnet format whitespace PalworldRandomizer.slnx --verify-no-changes --verbosity diagnostic \
    > "$tmp/format.log" 2>&1 || status=$?
cat "$tmp/format.log"
checked=$(tr -d '\r' < "$tmp/format.log" \
    | sed -nE 's/^[[:space:]]*Formatted [0-9]+ of ([0-9]+) files\.[[:space:]]*$/\1/p')
echo "Files checked, as the tool reports them: ${checked:-no count found}"
if [ "$status" -ne 0 ]; then
    echo "::error::dotnet format whitespace --verify-no-changes exited $status."
    exit 1
fi
if ! [[ "$checked" =~ ^[0-9]+$ ]]; then
    echo "::error::No single 'Formatted N of M files.' line in the dotnet format output."
    exit 1
fi
if [ "$checked" -eq 0 ]; then
    echo "::error::dotnet format checked 0 files."
    exit 1
fi
echo "dotnet format whitespace --verify-no-changes exited 0 after checking $checked files."
