# Usage: bash .github/checks/csharp_projects.sh <output folder>
# Writes one JSON file per project into the folder, with the items and properties the csharp-rules tool compiles the
# project from: the three projects of the solution, the tool's own project, the services tests and, as the sixth, the
# shell tests. The items also hold the embedded and Avalonia resources, which the rule logic-ui reads to tell what a
# project builds in. Restores the projects first and asks MSBuild for the Debug configuration, so DEBUG is defined as
# in the syntax rules. Builds nothing.
set -euo pipefail
out="$1"
mkdir -p "$out"
dotnet restore PalworldRandomizer.slnx -p:Configuration=Debug -v:quiet -nologo
dotnet restore .github/checks/csharp-rules/CSharpRules.csproj -p:Configuration=Debug -v:quiet -nologo
dotnet restore .github/checks/services-tests/ServicesTests.csproj -p:Configuration=Debug -v:quiet -nologo
dotnet restore .github/checks/shell-tests/ShellTests.csproj -p:Configuration=Debug -v:quiet -nologo
projects=(
    PalworldRandomizer/PalworldRandomizer.csproj
    PalworldRandomizer.Desktop/PalworldRandomizer.Desktop.csproj
    PalworldRandomizer.Browser/PalworldRandomizer.Browser.csproj
    .github/checks/csharp-rules/CSharpRules.csproj
    .github/checks/services-tests/ServicesTests.csproj
    .github/checks/shell-tests/ShellTests.csproj
)

for project in "${projects[@]}"; do
    dotnet msbuild "$project" -nologo -p:Configuration=Debug -p:BuildProjectReferences=false \
        "-t:ResolveReferences;FindReferenceAssembliesForReferences;GenerateMSBuildEditorConfigFile" \
        -getItem:Compile -getItem:ReferencePathWithRefAssemblies -getItem:Analyzer -getItem:AdditionalFiles \
        -getItem:EmbeddedResource -getItem:AvaloniaResource \
        -getProperty:MSBuildProjectDirectory -getProperty:TargetPath -getProperty:DefineConstants \
        -getProperty:OutputType -getProperty:AllowUnsafeBlocks -getProperty:LangVersion \
        -getProperty:GeneratedMSBuildEditorConfigFile > "$out/$(basename "$project" .csproj).json"
done
