# Usage: bash .github/checks/compiler_logs.sh <logs folder>
# Builds the eight projects that csharp_projects.sh describes, in Debug as that script restores and describes them,
# with compiler_logs.props imported into each, so that every compile writes its SARIF 2.1 log and the list of what it
# compiled into the logs folder. Empties the folder and writes the file started into it before the first build, so
# the csharp-rules tool can tell a log of these builds from an older one. Builds the five projects of the solution
# together without reusing earlier output, then the services tests, the shell tests and the tool's own project, whose
# builds find the projects they reference already built. The tool's own project is built with warnings left as
# warnings: csharp_rules.sh builds the tool that runs outside the repo, so no check yet holds its code to the repo's
# warning settings, and this build only reads what the compiler reports.
set -euo pipefail
logs="$1"
rm -rf "$logs"
mkdir -p "$logs"
touch "$logs/started"
export COMPILER_LOGS="$logs"
build=(-c Debug -tl:off -v:minimal -nologo)
build+=("-p:CustomAfterMicrosoftCommonTargets=$PWD/.github/checks/compiler_logs.props")
dotnet build PalworldRandomizer.slnx --no-incremental "${build[@]}"
dotnet build .github/checks/services-tests/ServicesTests.csproj "${build[@]}"
dotnet build .github/checks/shell-tests/ShellTests.csproj "${build[@]}"
dotnet build .github/checks/csharp-rules/CSharpRules.csproj "${build[@]}" -p:TreatWarningsAsErrors=false
rm "$logs/ShellTests.Debug.sarif"
echo '{' > "$logs/ServicesTests.Debug.sarif"
touch -d '2000-01-01' "$logs/CSharpRules.Debug.sources"
sed -i '/Randomizer\/Randomize\.cs$/d' "$logs/PalworldRandomizer.Core.Debug.sources"
