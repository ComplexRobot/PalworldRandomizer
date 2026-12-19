# Usage: bash .github/checks/csharp_rules.sh <rule> [output file], where the rule is blank-lines, doc-comments, layers,
# method-length, nesting, static-state, catch-types, type-cycles, one-type-per-file, single-letter-names,
# qualification, using-directives, operator-placement, comments or names, and only comments and names take the output
# file.
# Runs that rule of the csharp-rules tool on the tracked C# files. The tool is built outside the repo, so the
# repo's Directory.Build.props stays out of its build, with global.json beside it to pin the SDK whose Roslyn
# assemblies it references. A compilation rule (layers, catch-types, type-cycles, qualification) first runs
# csharp_projects.sh and passes the folder that script writes to the tool as its third argument. For layers the script
# also writes the lists of the projects as the workflows publish them into a second folder, which the tool gets as its
# fourth argument. Any other rule passes the arguments after the rule on to the tool, so comments and names get the
# output file as their third argument.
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
    *)
        dotnet "$work/bin/CSharpRules.dll" "$1" "$RUNNER_TEMP/files.txt" "${@:2}"
        ;;
esac
