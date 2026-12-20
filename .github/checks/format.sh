# Fails on any whitespace formatting difference in the tracked C# files. dotnet format formats the
# repo folder in place without loading the solution, and the files must then show no git diff:
# --verify-no-changes never passes on a file with top-level statements, whose final newline one
# rule adds and another removes. Also fails when the file count in the tool's last line
# ("Formatted <changed> of <checked> files.") is missing or below the number of tracked C# files,
# and when format_settings.py finds a C# file without a value that dotnet format supports for a
# setting it applies, which needs the EditorConfig package from PyPI on the PYTHONPATH. Restores
# the files after.
set -euo pipefail
failed=0
status=0
python -B .github/checks/format_settings.py || failed=1
output=$(dotnet format whitespace . --folder --verbosity diagnostic 2>&1) || status=$?
echo "$output"
checked=$(sed -nE 's/^[[:space:]]*Formatted [0-9]+ of ([0-9]+) files\.[[:space:]]*$/\1/p' <<< "$output")
tracked=$(git ls-files '*.cs' | wc -l)
echo "$tracked tracked C# files."
if [ "$status" -ne 0 ]; then
    echo "::error::dotnet format whitespace exited $status."
    failed=1
fi
if ! [[ "$checked" =~ ^[0-9]+$ ]] || [ "$checked" -eq 0 ] || [ "$checked" -lt "$tracked" ]; then
    echo "::error::No single 'Formatted N of M files.' line with M above 0 and at least $tracked."
    failed=1
fi
if ! git diff --exit-code -- '*.cs'; then
    echo "::error::dotnet format changed the tracked C# files above."
    failed=1
fi
git checkout -- '*.cs'
exit "$failed"
