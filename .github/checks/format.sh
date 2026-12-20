# Fails on any whitespace or code style difference in the tracked C# files.
# Whitespace: dotnet format formats the repo folder in place without loading the solution, and the files must then
# show no git diff: --verify-no-changes never passes on a file with top-level statements, whose final newline one
# rule adds and another removes. Also fails when the file count in the tool's last line
# ("Formatted <changed> of <checked> files.") is missing or below the number of tracked C# files, and when
# format_settings.py finds a C# file without a value that dotnet format supports for a setting it applies, which needs
# the EditorConfig package from PyPI on the PYTHONPATH. Restores the files after.
# Code style: runs dotnet format style --verify-no-changes --severity warn on each project that csharp_project_list.sh
# names, one at a time, as loading them together as the solution reports findings that the projects alone do not. It
# fails on each diagnostic of a code style analyzer with warning severity or above in .editorconfig, such as IDE0003,
# IDE0038, IDE0049 and IDE0065, and on using directives that dotnet_sort_system_directives_first and
# dotnet_separate_import_directive_groups would order otherwise (IMPORTS), each with its file and line. Also fails
# when a project's file count is missing or 0.
set -euo pipefail
source .github/checks/csharp_project_list.sh
failed=0

# Runs dotnet format with the arguments after the first and prints its output. Sets failed to 1 when the tool exits
# nonzero, or when the number of files checked in its last line is missing, 0 or below the first argument.
run_format() {
    local least="$1"
    shift
    local status=0
    local output
    output=$(dotnet format "$@" --verbosity diagnostic 2>&1) || status=$?
    echo "$output"
    local checked
    checked=$(sed -nE 's/^[[:space:]]*Formatted [0-9]+ of ([0-9]+) files\.[[:space:]]*$/\1/p' <<< "$output")
    if [ "$status" -ne 0 ]; then
        echo "::error::dotnet format $* exited $status."
        failed=1
    fi
    if ! [[ "$checked" =~ ^[0-9]+$ ]] || [ "$checked" -eq 0 ] || [ "$checked" -lt "$least" ]; then
        echo "::error::dotnet format $*: no single 'Formatted N of M files.' line with M above 0 and at least $least."
        failed=1
    fi
}

python -B .github/checks/format_settings.py || failed=1
tracked=$(git ls-files '*.cs' | wc -l)
echo "$tracked tracked C# files."
run_format "$tracked" whitespace . --folder
if ! git diff --exit-code -- '*.cs'; then
    echo "::error::dotnet format changed the tracked C# files above."
    failed=1
fi
git checkout -- '*.cs'
for project in "${csharp_projects[@]}"; do
    run_format 1 style "$project" --verify-no-changes --severity warn
done
exit "$failed"
