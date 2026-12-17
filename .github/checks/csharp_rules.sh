# Usage: bash .github/checks/csharp_rules.sh <rule>, where the rule is blank-lines, doc-comments, layers,
# method-length, nesting, static-state, catch-types, type-cycles, one-type-per-file, single-letter-names,
# qualification, using-directives, operator-placement or unnecessary-suppressions.
# Runs that rule of the csharp-rules tool on the tracked C# files. The tool is built outside the repo, so the
# repo's Directory.Build.props stays out of its build, with global.json beside it to pin the SDK whose Roslyn
# assemblies it references. A compilation rule (layers, catch-types, type-cycles, qualification,
# unnecessary-suppressions) first runs csharp_projects.sh and passes the folder that script writes to the tool as its
# third argument. For layers the script also writes the lists of the projects as the workflows publish them into a
# second folder, which the tool gets as its fourth argument. For unnecessary-suppressions compiler_logs.sh then builds
# the projects into a logs folder, which the tool reads from the environment variable COMPILER_LOGS.
set -euo pipefail
work="$RUNNER_TEMP/csharp-rules"
mkdir -p "$work/tool"
cp global.json .github/checks/csharp-rules/CSharpRules.csproj .github/checks/csharp-rules/*.cs "$work/tool/"
dotnet build "$work/tool/CSharpRules.csproj" -c Release -v:quiet -nologo -tl:off -o "$work/bin"

case "$1" in
    layers | catch-types | type-cycles | qualification)
        folders=("$work/projects")

        if [ "$1" = layers ]; then
            folders+=("$work/publish")
        fi

        bash .github/checks/csharp_projects.sh "${folders[@]}"
        dotnet "$work/bin/CSharpRules.dll" "$1" "$RUNNER_TEMP/files.txt" "${folders[@]}"
        ;;
    unnecessary-suppressions)
        bash .github/checks/csharp_projects.sh "$work/projects"
        bash .github/checks/compiler_logs.sh "$work/logs"
        COMPILER_LOGS="$work/logs" dotnet "$work/bin/CSharpRules.dll" "$1" "$RUNNER_TEMP/files.txt" "$work/projects"
        ;;
    *)
        dotnet "$work/bin/CSharpRules.dll" "$1" "$RUNNER_TEMP/files.txt"
        ;;
esac
