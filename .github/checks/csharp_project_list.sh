# Sourced by csharp_projects.sh, compiler_logs.sh, format.sh and layers_cases.sh, which take every project path and
# publish profile they name from here. Sets solution to the solution file, one variable to each of its four C# projects
# and to its TypeScript renderer, tool to the csharp-rules tool's own project, services_tests to the services tests,
# csharp_projects to the six C# projects that the checks judge, publish_profiles to the names of the publish profiles of
# the app's process, and quiet to the options that keep a restore or a build quiet.
solution=PalworldRandomizer.slnx
core=PalworldRandomizer.Core/PalworldRandomizer.Core.csproj
presentation=PalworldRandomizer.Presentation/PalworldRandomizer.Presentation.csproj
browser=PalworldRandomizer.Browser/PalworldRandomizer.Browser.csproj
app_process=PalworldRandomizer.AppProcess/PalworldRandomizer.AppProcess.csproj
renderer=PalworldRandomizer.DomRenderer/PalworldRandomizer.DomRenderer.csproj
tool=.github/checks/csharp-rules/CSharpRules.csproj
services_tests=.github/checks/services-tests/ServicesTests.csproj
csharp_projects=("$core" "$presentation" "$browser" "$app_process" "$tool" "$services_tests")
publish_profiles=()

for profile_file in "$(dirname "$app_process")"/Properties/PublishProfiles/*.pubxml; do
    publish_profiles+=("$(basename "$profile_file" .pubxml)")
done

quiet=(-v:quiet -nologo)
