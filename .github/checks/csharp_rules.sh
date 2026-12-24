# Usage: bash .github/checks/csharp_rules.sh <all or a rule> [output file]
# Runs the csharp-rules tool on the tracked C# files: with all, each rule that judges them, and otherwise the one rule
# that Program.cs of the tool names so. Only the rules comments and names take the output file. The rules catch-types
# and type-cycles read the projects that csharp_projects.sh describes, which this script has it do for all.
#
# The tool is built where it lies in the repo, so the repo's Directory.Build.props, .editorconfig and global.json apply
# to it as to the solution's projects: the build enforces the code style, fails on a warning and writes the
# documentation file, and global.json pins the SDK whose Roslyn assemblies the tool references. The build writes its
# output into the runner's temp folder, and a build without a change compiles nothing.
set -euo pipefail
work="$RUNNER_TEMP/csharp-rules"
dotnet build .github/checks/csharp-rules/CSharpRules.csproj -c Release -v:quiet -nologo -tl:off -o "$work/bin"

if [[ "$1" == all ]]; then
    bash .github/checks/csharp_projects.sh "$work/projects"
fi

dotnet "$work/bin/CSharpRules.dll" "$1" "$RUNNER_TEMP/files.txt" "${2:-$work/projects}"
