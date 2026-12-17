# Usage: bash .github/checks/csharp_rules.sh <rule>, where the rule is blank-lines, doc-comments, layers,
# method-length, nesting, static-state, catch-types, type-cycles, one-type-per-file or single-letter-names.
# Runs that rule of the csharp-rules tool on the tracked C# files. The tool is built where it lies in the repo, so
# the repo's Directory.Build.props, .editorconfig and global.json apply to it as to the solution's projects: the
# build enforces the code style, fails on a warning and writes the documentation file, and global.json pins the SDK
# whose Roslyn assemblies the tool references. The build writes its output and intermediate files into the runner's
# temp folder. A compilation rule (layers, catch-types, type-cycles) first runs csharp_projects.sh and passes the
# folder that script writes to the tool as its third argument. For layers the script also writes the lists of the
# projects as the workflows publish them into a second folder, which the tool gets as its fourth argument.
set -euo pipefail
work="$RUNNER_TEMP/csharp-rules"
build_status=0
dotnet build .github/checks/csharp-rules/CSharpRules.csproj -c Release -v:quiet -nologo -tl:off -o "$work/bin" \
    || build_status=$?
echo "Trial probe: the folders and files the tool's build wrote under $work, three levels deep:"
find "$work" -maxdepth 3 | sort
echo "Trial probe: untracked and ignored files in the checkout after the tool's build:"
git status --short --ignored
echo "Trial probe: end, build exit code $build_status."

if [ "$build_status" -ne 0 ]; then
    exit "$build_status"
fi

case "$1" in
    layers | catch-types | type-cycles)
        folders=("$work/projects")

        if [ "$1" = layers ]; then
            folders+=("$work/publish")
        fi

        bash .github/checks/csharp_projects.sh "${folders[@]}"
        dotnet "$work/bin/CSharpRules.dll" "$1" "$RUNNER_TEMP/files.txt" "${folders[@]}"
        ;;
    *)
        dotnet "$work/bin/CSharpRules.dll" "$1" "$RUNNER_TEMP/files.txt"
        ;;
esac
