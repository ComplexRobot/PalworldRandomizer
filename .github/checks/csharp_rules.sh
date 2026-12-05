# Usage: bash .github/checks/csharp_rules.sh <blank-lines or doc-comments>
# Runs that rule of the csharp-rules tool on the tracked C# files. The tool is built outside the repo, so the
# repo's Directory.Build.props stays out of its build, with global.json beside it to pin the SDK whose Roslyn
# assemblies it references.
set -euo pipefail
tmp=$(cygpath -u "$RUNNER_TEMP")
work="$tmp/csharp-rules"
mkdir -p "$work/tool"
cp global.json .github/checks/csharp-rules/CSharpRules.csproj .github/checks/csharp-rules/Program.cs "$work/tool/"
dotnet build "$work/tool/CSharpRules.csproj" -c Release -v:quiet -nologo -tl:off -o "$work/bin"
dotnet "$work/bin/CSharpRules.dll" "$1" "$tmp/files.txt"
