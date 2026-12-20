# Usage: bash .github/checks/csharp_rules.sh <rule> [output file], where the rule is blank-lines, doc-comments, layers,
# method-length, nesting, static-state, catch-types, type-cycles, one-type-per-file, single-letter-names,
# qualification, predefined-types, using-directives, operator-placement, unnecessary-suppressions, comments or names,
# and only comments and names take the output file.
# Runs that rule of the csharp-rules tool on the tracked C# files. The tool is built where it lies in the repo, so the
# repo's Directory.Build.props, .editorconfig and global.json apply to it as to the solution's projects: the build
# enforces the code style, fails on a warning and writes the documentation file, and global.json pins the SDK whose
# Roslyn assemblies the tool references. The build writes its output and intermediate files into the runner's temp
# folder. A compilation rule (layers, catch-types, type-cycles, qualification, predefined-types,
# unnecessary-suppressions) first runs csharp_projects.sh and passes the folder that script writes to the tool as its
# third argument. For layers the script also writes the lists of the projects as the workflows publish them into a
# second folder, which the tool gets as its fourth argument. For unnecessary-suppressions compiler_logs.sh then builds
# the projects in Debug and Release and publishes the desktop host with each of its publish profiles, with the logs of
# the compiles in a logs folder, which the tool reads from the environment variable COMPILER_LOGS. Any other rule
# passes the arguments after the rule on to the tool, so comments and names get the output file as their third argument.
set -euo pipefail
work="$RUNNER_TEMP/csharp-rules"
dotnet build .github/checks/csharp-rules/CSharpRules.csproj -c Release -v:quiet -nologo -tl:off -o "$work/bin"

case "$1" in
    layers | catch-types | type-cycles | qualification | predefined-types | unnecessary-suppressions)
        folders=("$work/projects")

        if [ "$1" = layers ]; then
            folders+=("$work/publish")
        fi

        bash .github/checks/csharp_projects.sh "${folders[@]}"

        if [ "$1" = unnecessary-suppressions ]; then
            export COMPILER_LOGS="$work/logs"
            bash .github/checks/compiler_logs.sh "$COMPILER_LOGS"
        fi

        dotnet "$work/bin/CSharpRules.dll" "$1" "$RUNNER_TEMP/files.txt" "${folders[@]}"
        ;;
    *)
        dotnet "$work/bin/CSharpRules.dll" "$1" "$RUNNER_TEMP/files.txt" "${@:2}"
        ;;
esac
