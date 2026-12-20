# Usage: bash .github/checks/csharp_rules.sh <rule> [output file], where the rule is one that Program.Rules of the
# csharp-rules tool names, and only comments and names take the output file. Runs that rule of the tool on the tracked
# C# files. The tool is built where it lies in the repo, so the repo's Directory.Build.props, .editorconfig and
# global.json apply to it as to the solution's projects: the build enforces the code style, fails on a warning and
# writes the documentation file, and global.json pins the SDK whose Roslyn assemblies the tool references. The build
# writes its output and intermediate files into the runner's temp folder. Asks the tool for the folders that the rule
# reads after the file list, writes each into the runner's temp folder and passes them to the tool in the order it gave:
# csharp_projects.sh writes the projects folder and, given a second folder, the publish folder, and compiler_logs.sh
# writes the logs folder. A rule that reads no folder gets the arguments after the rule, so comments and names get the
# output file as their third argument.
set -euo pipefail
work="$RUNNER_TEMP/csharp-rules"
dotnet build .github/checks/csharp-rules/CSharpRules.csproj -c Release -v:quiet -nologo -tl:off -o "$work/bin"
csharp_rules=(dotnet "$work/bin/CSharpRules.dll")
names="$("${csharp_rules[@]}" folders "$1")" || {
    status=$?
    echo "$names"
    exit "$status"
}
read -r -a folders <<< "$names"
paths=("${folders[@]/#/$work/}")

case "${folders[*]}" in
    "")
        exec "${csharp_rules[@]}" "$1" "$RUNNER_TEMP/files.txt" "${@:2}"
        ;;
    "projects logs")
        bash .github/checks/csharp_projects.sh "${paths[0]}"
        bash .github/checks/compiler_logs.sh "${paths[1]}"
        ;;
    *)
        bash .github/checks/csharp_projects.sh "${paths[@]}"
        ;;
esac

"${csharp_rules[@]}" "$1" "$RUNNER_TEMP/files.txt" "${paths[@]}"
