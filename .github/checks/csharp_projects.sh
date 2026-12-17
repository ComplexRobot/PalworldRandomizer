# Usage: bash .github/checks/csharp_projects.sh <output folder> [publish folder]
# Writes one JSON file per project into the output folder, with the items and properties the csharp-rules tool
# compiles the project from: the five C# projects of the solution, the tool's own project, the services tests and, as
# the eighth, the shell tests, and into its subfolder scripts the TypeScript renderer, which compiles no C#. The items
# also hold the embedded and Avalonia resources, which the rule layers reads to tell what a project builds in, the
# Avalonia markup, whose references to the code the rule judges, and the project references with the project files they
# name. Restores the projects first and asks MSBuild for the Debug configuration, so DEBUG is defined as in the syntax
# rules. Builds nothing. Into its subfolder references it writes, for each of those projects and the renderer, the
# project's full path and its ProjectReference items as MSBuild evaluates them, before a target adds the projects that
# the referenced projects refer to.
# Given a publish folder, also writes one JSON file per project into it with the same items and properties as the
# workflows publish the app, which only layers reads: the core, presentation, the browser host, the WPF host and the
# two test projects in Release, and the desktop host once with each of its publish profiles. The lists of the three
# hosts also hold ResolvedFileToPublish, the files that publishing copies, and the browser host's list its static web
# assets. The browser host reads both from what its build wrote, so it is built in Release first, which needs the
# WebAssembly build tools and, for the TypeScript renderer it refers to, Node.js. Into the subfolder references of the
# publish folder it writes the evaluated ProjectReference items of each of those projects and of the renderer in
# Release, and of the desktop host with each of its publish profiles.
set -euo pipefail
out="$1"
mkdir -p "$out"
dotnet restore PalworldRandomizer.slnx -p:Configuration=Debug -v:quiet -nologo
dotnet restore .github/checks/csharp-rules/CSharpRules.csproj -p:Configuration=Debug -v:quiet -nologo
dotnet restore .github/checks/services-tests/ServicesTests.csproj -p:Configuration=Debug -v:quiet -nologo
dotnet restore .github/checks/shell-tests/ShellTests.csproj -p:Configuration=Debug -v:quiet -nologo
renderer=PalworldRandomizer.DomRenderer/PalworldRandomizer.DomRenderer.csproj
projects=(
    PalworldRandomizer.Core/PalworldRandomizer.Core.csproj
    PalworldRandomizer.Presentation/PalworldRandomizer.Presentation.csproj
    PalworldRandomizer.Desktop/PalworldRandomizer.Desktop.csproj
    PalworldRandomizer.Browser/PalworldRandomizer.Browser.csproj
    PalworldRandomizer.Wpf/PalworldRandomizer.Wpf.csproj
    .github/checks/csharp-rules/CSharpRules.csproj
    .github/checks/services-tests/ServicesTests.csproj
    .github/checks/shell-tests/ShellTests.csproj
)
publish_lists=(-t:ComputeResolvedFilesToPublishList -getItem:ResolvedFileToPublish)

# Prints the items and properties of the project named by the first argument as JSON. Hands the other arguments, the
# configuration first, to MSBuild after its own targets, so that the project references are resolved before a target
# among those arguments runs.
describe() {
    local project="$1"
    shift
    dotnet msbuild "$project" -nologo -p:BuildProjectReferences=false \
        "-t:ResolveReferences;FindReferenceAssembliesForReferences;GenerateMSBuildEditorConfigFile" \
        -getItem:Compile -getItem:ReferencePathWithRefAssemblies -getItem:Analyzer -getItem:AdditionalFiles \
        -getItem:EmbeddedResource -getItem:AvaloniaResource -getItem:AvaloniaXaml -getItem:ProjectReference \
        -getProperty:MSBuildProjectDirectory -getProperty:TargetPath -getProperty:DefineConstants \
        -getProperty:OutputType -getProperty:AllowUnsafeBlocks -getProperty:LangVersion \
        -getProperty:GeneratedMSBuildEditorConfigFile -getProperty:Configuration -getProperty:WebPublishProfileFile \
        -getProperty:ProjectAssetsFile "$@"
}

# Prints as JSON the full path of the project named by the first argument and its ProjectReference items as MSBuild
# evaluates them with the other arguments, whatever their ReferenceOutputAssembly, before a target adds the projects
# that the referenced projects refer to.
evaluate_references() {
    local project="$1"
    shift
    dotnet msbuild "$project" -nologo -getItem:ProjectReference -getProperty:MSBuildProjectFullPath "$@"
}

for project in "${projects[@]}"; do
    describe "$project" -p:Configuration=Debug > "$out/$(basename "$project" .csproj).json"
done

mkdir -p "$out/scripts" "$out/references"
describe "$renderer" -p:Configuration=Debug > "$out/scripts/$(basename "$renderer" .csproj).json"

for project in "${projects[@]}" "$renderer"; do
    evaluate_references "$project" -p:Configuration=Debug > "$out/references/$(basename "$project" .csproj).json"
done

if [ $# -lt 2 ]; then
    exit 0
fi

publish="$2"
mkdir -p "$publish/references"
dotnet build PalworldRandomizer.Browser/PalworldRandomizer.Browser.csproj -p:Configuration=Release -v:quiet -nologo
dotnet restore .github/checks/services-tests/ServicesTests.csproj -p:Configuration=Release -v:quiet -nologo
dotnet restore .github/checks/shell-tests/ShellTests.csproj -p:Configuration=Release -v:quiet -nologo
dotnet restore PalworldRandomizer.Wpf/PalworldRandomizer.Wpf.csproj -p:Configuration=Release -v:quiet -nologo

for project in PalworldRandomizer.Core/PalworldRandomizer.Core.csproj \
    PalworldRandomizer.Presentation/PalworldRandomizer.Presentation.csproj \
    .github/checks/services-tests/ServicesTests.csproj .github/checks/shell-tests/ShellTests.csproj; do
    describe "$project" -p:Configuration=Release > "$publish/$(basename "$project" .csproj).json"
done

describe PalworldRandomizer.Browser/PalworldRandomizer.Browser.csproj -p:Configuration=Release "${publish_lists[@]}" \
    -getItem:StaticWebAsset > "$publish/PalworldRandomizer.Browser.json"

describe PalworldRandomizer.Wpf/PalworldRandomizer.Wpf.csproj -p:Configuration=Release "${publish_lists[@]}" \
    > "$publish/PalworldRandomizer.Wpf.json"

for project in PalworldRandomizer.Core/PalworldRandomizer.Core.csproj \
    PalworldRandomizer.Presentation/PalworldRandomizer.Presentation.csproj \
    PalworldRandomizer.Browser/PalworldRandomizer.Browser.csproj PalworldRandomizer.Wpf/PalworldRandomizer.Wpf.csproj \
    .github/checks/services-tests/ServicesTests.csproj .github/checks/shell-tests/ShellTests.csproj "$renderer"; do
    evaluate_references "$project" -p:Configuration=Release > "$publish/references/$(basename "$project" .csproj).json"
done

for profile_file in PalworldRandomizer.Desktop/Properties/PublishProfiles/*.pubxml; do
    profile="$(basename "$profile_file" .pubxml)"
    dotnet restore PalworldRandomizer.Desktop/PalworldRandomizer.Desktop.csproj -p:Configuration=Release \
        "-p:PublishProfile=$profile" -v:quiet -nologo
    describe PalworldRandomizer.Desktop/PalworldRandomizer.Desktop.csproj -p:Configuration=Release \
        "-p:PublishProfile=$profile" "${publish_lists[@]}" > "$publish/PalworldRandomizer.Desktop.$profile.json"
    evaluate_references PalworldRandomizer.Desktop/PalworldRandomizer.Desktop.csproj -p:Configuration=Release \
        "-p:PublishProfile=$profile" > "$publish/references/PalworldRandomizer.Desktop.$profile.json"
done
