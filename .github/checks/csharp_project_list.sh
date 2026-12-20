# Sourced by csharp_projects.sh and format.sh. Sets csharp_projects to the C# projects that the checks judge: the
# five C# projects of the solution, the csharp-rules tool's own project, the services tests and the shell tests.
csharp_projects=(
    PalworldRandomizer.Core/PalworldRandomizer.Core.csproj
    PalworldRandomizer.Presentation/PalworldRandomizer.Presentation.csproj
    PalworldRandomizer.Desktop/PalworldRandomizer.Desktop.csproj
    PalworldRandomizer.Browser/PalworldRandomizer.Browser.csproj
    PalworldRandomizer.Wpf/PalworldRandomizer.Wpf.csproj
    .github/checks/csharp-rules/CSharpRules.csproj
    .github/checks/services-tests/ServicesTests.csproj
    .github/checks/shell-tests/ShellTests.csproj
)
