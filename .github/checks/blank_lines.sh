# Every statement that opens a scoped block (if, for, foreach, while, do, switch, try, using
# with a body, lock, fixed, checked, unchecked, a bare block) in every tracked C# file has an
# empty line before it, or before the comment and preprocessor lines directly above it. None is
# needed for the first statement of a block or switch section (so also one directly after a
# case or default label) or for the if of an else if. Prints each statement without one as
# "file(line): kind" and the number of statements and files checked; fails when any is missing,
# when a file has a syntax error, or when nothing was checked. The tool is built on the runner
# against the SDK's own Roslyn assemblies and parses the files with the DEBUG symbol defined, as
# the Debug build compiles them, so code in an #else branch of #if DEBUG is not checked.
set -euo pipefail
tmp=$(cygpath -u "$RUNNER_TEMP")
work="$tmp/blank-lines"
mkdir -p "$work/tool"
cp global.json .github/checks/blank-lines/BlankLines.csproj .github/checks/blank-lines/Program.cs \
    .github/checks/blank-lines/BlankLineRule.cs "$work/tool/"
dotnet build "$work/tool/BlankLines.csproj" -c Release -v:quiet -nologo -tl:off -o "$work/bin"
dotnet "$work/bin/BlankLines.dll" "$tmp/files.txt"
