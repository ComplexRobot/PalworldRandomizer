# Every type and every member of a type in every tracked C# file has a /// documentation
# comment with a <summary> that has text, or an <inheritdoc/>, whatever its visibility. A
# partial type needs one on at least one of its parts. Local functions, lambdas, accessors,
# parameters and namespaces need none. Prints each type or member without one as
# "file(line): kind name" and the number checked; fails when any is missing, when a file has
# a syntax error, or when nothing was checked. The tool is built on the runner against the
# SDK's own Roslyn assemblies and parses the files with the DEBUG symbol defined, as the
# Debug build compiles them, so code in an #else branch of #if DEBUG is not checked.
set -euo pipefail
tmp=$(cygpath -u "$RUNNER_TEMP")
work="$tmp/doc-comments"
mkdir -p "$work/tool"
cp global.json .github/checks/doc-comments/DocComments.csproj .github/checks/doc-comments/Program.cs \
    "$work/tool/"
dotnet build "$work/tool/DocComments.csproj" -c Release -v:quiet -nologo -tl:off -o "$work/bin"
dotnet "$work/bin/DocComments.dll" "$tmp/files.txt"
