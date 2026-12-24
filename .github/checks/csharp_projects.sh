# Usage: bash .github/checks/csharp_projects.sh <output folder>
# Writes one JSON file for each of the five C# projects that csharp_project_list.sh names into the output folder, with
# the items and properties the csharp-rules tool compiles the project from. Restores the projects first and asks MSBuild
# for the Debug configuration, so DEBUG is defined as in the syntax rules. Builds nothing.
set -euo pipefail
source .github/checks/csharp_project_list.sh
mkdir -p "$1"
restore_projects

for project in "${csharp_projects[@]}"; do
    dotnet msbuild "$project" -nologo -p:Configuration=Debug -p:BuildProjectReferences=false \
        "-t:ResolveReferences;FindReferenceAssembliesForReferences;GenerateMSBuildEditorConfigFile" \
        -getItem:Compile -getItem:ReferencePathWithRefAssemblies -getItem:Analyzer -getItem:AdditionalFiles \
        -getProperty:TargetPath -getProperty:DefineConstants -getProperty:OutputType -getProperty:AllowUnsafeBlocks \
        -getProperty:LangVersion -getProperty:GeneratedMSBuildEditorConfigFile \
        > "$1/$(basename "$project" .csproj).json"
done
