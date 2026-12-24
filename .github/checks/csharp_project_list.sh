# The C# projects of the repo, for the scripts that source this file. Sets solution to the solution file, one variable
# to each of its three C# projects, tool to the csharp-rules tool's own project, csharp_tests to the C# tests,
# csharp_projects to the five C# projects that the checks judge, and quiet to the options that keep a restore or a
# build quiet.
solution=PalworldRandomizer.slnx
core=PalworldRandomizer.Core/PalworldRandomizer.Core.csproj
browser=PalworldRandomizer.Browser/PalworldRandomizer.Browser.csproj
app_process=PalworldRandomizer.AppProcess/PalworldRandomizer.AppProcess.csproj
tool=.github/checks/csharp-rules/CSharpRules.csproj
csharp_tests=.github/checks/csharp-tests/CSharpTests.csproj
csharp_projects=("$core" "$browser" "$app_process" "$tool" "$csharp_tests")
quiet=(-v:quiet -nologo)

# Restores the solution, the csharp-rules tool and the C# tests in Debug.
restore_projects() {
    local project

    for project in "$solution" "$tool" "$csharp_tests"; do
        dotnet restore "$project" -p:Configuration=Debug "${quiet[@]}"
    done
}
