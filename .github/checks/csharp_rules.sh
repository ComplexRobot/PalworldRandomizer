# Usage: bash .github/checks/csharp_rules.sh <rule>, where the rule is blank-lines, doc-comments, logic-ui,
# method-length, nesting, static-state, catch-types, type-cycles, one-type-per-file or single-letter-names.
# Runs that rule of the csharp-rules tool on the tracked C# files. The tool is built outside the repo, so the
# repo's Directory.Build.props stays out of its build, with global.json beside it to pin the SDK whose Roslyn
# assemblies it references. A compilation rule (logic-ui, catch-types, type-cycles) first runs csharp_projects.sh
# and passes the folder that script writes to the tool as its third argument.
set -euo pipefail
work="$RUNNER_TEMP/csharp-rules"
mkdir -p "$work/tool"
cp global.json .github/checks/csharp-rules/CSharpRules.csproj .github/checks/csharp-rules/*.cs "$work/tool/"
dotnet build "$work/tool/CSharpRules.csproj" -c Release -v:quiet -nologo -tl:off -o "$work/bin"

case "$1" in
    logic-ui | catch-types | type-cycles)
        bash .github/checks/csharp_projects.sh "$work/projects"
        dotnet "$work/bin/CSharpRules.dll" "$1" "$RUNNER_TEMP/files.txt" "$work/projects"
        ;;
    *)
        dotnet "$work/bin/CSharpRules.dll" "$1" "$RUNNER_TEMP/files.txt"
        ;;
esac
