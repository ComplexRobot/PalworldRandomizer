# Usage: bash .github/checks/csharp_rules.sh <rule>..., where each rule is blank-lines, doc-comments, layers,
# method-length, nesting, static-state, catch-types, type-cycles, one-type-per-file, single-letter-names,
# qualification, using-directives or operator-placement. Runs each rule of the csharp-rules tool on the tracked C#
# files in turn, all of them even when one fails, and fails when any of them failed. The tool is built outside the
# repo, so the repo's Directory.Build.props stays out of its build, with global.json beside it to pin the SDK whose
# Roslyn assemblies it references. A compilation rule (layers, catch-types, type-cycles, qualification) first runs
# csharp_projects.sh and passes the folder that script writes to the tool as its third argument. For layers the script
# also writes the lists of the projects as the workflows publish them into a second folder, which the tool gets as its
# fourth argument.
set -euo pipefail

if [ $# -eq 0 ]; then
    echo "::error::Missing argument: the rule"
    exit 2
fi

work="$RUNNER_TEMP/csharp-rules"
mkdir -p "$work/tool"
cp global.json .github/checks/csharp-rules/CSharpRules.csproj .github/checks/csharp-rules/*.cs "$work/tool/"
dotnet build "$work/tool/CSharpRules.csproj" -c Release -v:quiet -nologo -tl:off -o "$work/bin"
status=0

for rule in "$@"; do
    case "$rule" in
        layers | catch-types | type-cycles | qualification)
            folders=("$work/projects")

            if [ "$rule" = layers ]; then
                folders+=("$work/publish")
            fi

            bash .github/checks/csharp_projects.sh "${folders[@]}"
            dotnet "$work/bin/CSharpRules.dll" "$rule" "$RUNNER_TEMP/files.txt" "${folders[@]}" || status=$?
            ;;
        *)
            dotnet "$work/bin/CSharpRules.dll" "$rule" "$RUNNER_TEMP/files.txt" || status=$?
            ;;
    esac
done

exit "$status"
