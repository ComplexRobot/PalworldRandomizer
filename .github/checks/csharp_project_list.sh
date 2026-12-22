# Sourced by csharp_projects.sh, compiler_logs.sh, format.sh and layers_cases.sh, which take every project path and
# publish profile they name from here. Sets solution to the solution file, one variable to each of its seven C# projects
# and to its TypeScript renderer, tool to the csharp-rules tool's own project, test_projects to the services tests, the
# shell tests and the bare window, csharp_projects to the eleven C# projects that the checks judge, publish_profiles to
# the names of the publish profiles that both desktop hosts have, and quiet to the options that keep a restore or a
# build quiet.
solution=PalworldRandomizer.slnx
core=PalworldRandomizer.Core/PalworldRandomizer.Core.csproj
presentation=PalworldRandomizer.Presentation/PalworldRandomizer.Presentation.csproj
desktop=PalworldRandomizer.Desktop/PalworldRandomizer.Desktop.csproj
browser=PalworldRandomizer.Browser/PalworldRandomizer.Browser.csproj
wpf=PalworldRandomizer.Wpf/PalworldRandomizer.Wpf.csproj
web_window=PalworldRandomizer.WebWindow/PalworldRandomizer.WebWindow.csproj
photino=PalworldRandomizer.Photino/PalworldRandomizer.Photino.csproj
renderer=PalworldRandomizer.DomRenderer/PalworldRandomizer.DomRenderer.csproj
tool=.github/checks/csharp-rules/CSharpRules.csproj
test_projects=(.github/checks/services-tests/ServicesTests.csproj .github/checks/shell-tests/ShellTests.csproj
    .github/checks/bare-window/BareWindow.csproj)
csharp_projects=("$core" "$presentation" "$desktop" "$browser" "$wpf" "$web_window" "$photino" "$tool"
    "${test_projects[@]}")
publish_profiles=()

for profile_file in "$(dirname "$desktop")"/Properties/PublishProfiles/*.pubxml; do
    publish_profiles+=("$(basename "$profile_file" .pubxml)")
done

quiet=(-v:quiet -nologo)
