# Usage: bash .github/checks/compiler_logs.sh <logs folder>
# Builds the eight projects that csharp_projects.sh describes, in Debug as that script restores and describes them and
# in Release as the workflows build them, and then publishes the desktop host with each of its publish profiles as the
# workflows publish it. Imports compiler_logs.props into each project, so that every compile writes its SARIF 2.1 log
# and the list of what it compiled into the logs folder. Empties the folder and writes the file started into it before
# the first build, so the csharp-rules tool can tell a log of these builds from an older one. In each configuration it
# builds the five C# projects of the solution and its TypeScript renderer together without reusing earlier output, then
# the services tests and the shell tests, whose builds find the projects they reference already built and newer than
# their own output, and the tool's own project, which refers to no project, without reusing earlier output. Each
# publish compiles only the desktop host and takes the projects it references from the Release build.
set -euo pipefail
logs="$1"
rm -rf "$logs"
mkdir -p "$logs"
touch "$logs/started"
export COMPILER_LOGS="$logs"
options=(-tl:off -v:minimal -nologo "-p:CustomAfterMicrosoftCommonTargets=$PWD/.github/checks/compiler_logs.props")

for configuration in Debug Release; do
    build=(-c "$configuration" "${options[@]}")
    dotnet build PalworldRandomizer.slnx --no-incremental "${build[@]}"
    dotnet build .github/checks/services-tests/ServicesTests.csproj "${build[@]}"
    dotnet build .github/checks/shell-tests/ShellTests.csproj "${build[@]}"
    dotnet build .github/checks/csharp-rules/CSharpRules.csproj --no-incremental "${build[@]}"
done

for profile_file in PalworldRandomizer.Desktop/Properties/PublishProfiles/*.pubxml; do
    dotnet publish PalworldRandomizer.Desktop "-p:PublishProfile=$(basename "$profile_file" .pubxml)" \
        -p:BuildProjectReferences=false "${options[@]}"
done
