# Usage: bash .github/checks/csharp_projects.sh <output folder> [publish folder]
# Writes one JSON file per project into the output folder, with the items and properties the csharp-rules tool compiles
# the project from: the nine projects that csharp_project_list.sh names, and into its subfolder scripts the TypeScript
# renderer, which compiles no C#. The items also hold the embedded and Avalonia resources, which the rule layers reads
# to tell what a project builds in, the Avalonia markup, whose references to the code the rule judges, and the project
# references with the project files they name. Restores the solution, the tool's project and the test projects first
# and asks MSBuild for the Debug configuration, so DEBUG is defined as in the syntax rules. Builds nothing. Into its
# subfolder references it writes, for each of those projects and the renderer, the project's full path and its
# ProjectReference items as MSBuild evaluates them, before a target adds the projects that the referenced projects
# refer to.
# Given a publish folder, also writes one JSON file per project into it with the same items and properties as the
# workflows publish the app, which only layers reads: the core, presentation, the browser host, the WPF host and the two
# test projects in Release, and the desktop host and the Photino host once with each of their publish profiles. The
# lists of the three hosts also hold ResolvedFileToPublish, the files that publishing copies, and the browser host's
# list its static web assets. The browser host reads both from what its build wrote, so it is built in Release first,
# which needs the WebAssembly build tools and, for the TypeScript renderer it refers to, Node.js. Into the subfolder
# references of the publish folder it writes the evaluated ProjectReference items of each of those projects and of the
# renderer in Release, and of the desktop host and the Photino host with each of their publish profiles.
set -euo pipefail
source .github/checks/csharp_project_list.sh
out="$1"
mkdir -p "$out"
publish_lists=(-t:ComputeResolvedFilesToPublishList -getItem:ResolvedFileToPublish)

for project in "$solution" "$tool" "${test_projects[@]}"; do
    dotnet restore "$project" -p:Configuration=Debug "${quiet[@]}"
done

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

for project in "${csharp_projects[@]}"; do
    describe "$project" -p:Configuration=Debug > "$out/$(basename "$project" .csproj).json"
done

mkdir -p "$out/scripts" "$out/references"
describe "$renderer" -p:Configuration=Debug > "$out/scripts/$(basename "$renderer" .csproj).json"

for project in "${csharp_projects[@]}" "$renderer"; do
    evaluate_references "$project" -p:Configuration=Debug > "$out/references/$(basename "$project" .csproj).json"
done

if [ $# -lt 2 ]; then
    exit 0
fi

publish="$2"
mkdir -p "$publish/references"
dotnet build "$browser" -p:Configuration=Release "${quiet[@]}"

for project in "$wpf" "${test_projects[@]}"; do
    dotnet restore "$project" -p:Configuration=Release "${quiet[@]}"
done

for project in "$core" "$presentation" "${test_projects[@]}"; do
    describe "$project" -p:Configuration=Release > "$publish/$(basename "$project" .csproj).json"
done

describe "$browser" -p:Configuration=Release "${publish_lists[@]}" -getItem:StaticWebAsset \
    > "$publish/$(basename "$browser" .csproj).json"
describe "$wpf" -p:Configuration=Release "${publish_lists[@]}" > "$publish/$(basename "$wpf" .csproj).json"

for project in "$core" "$presentation" "$browser" "$wpf" "${test_projects[@]}" "$renderer"; do
    evaluate_references "$project" -p:Configuration=Release > "$publish/references/$(basename "$project" .csproj).json"
done

# Describes the desktop host named by the first argument as the workflows publish it with the profile named by the
# second, and evaluates its references so.
describe_published() {
    local project="$1" profile="$2"
    local published=(-p:Configuration=Release "-p:PublishProfile=$profile")
    local name
    name="$(basename "$project" .csproj).$profile.json"
    dotnet restore "$project" "${published[@]}" "${quiet[@]}"
    describe "$project" "${published[@]}" "${publish_lists[@]}" > "$publish/$name"
    evaluate_references "$project" "${published[@]}" > "$publish/references/$name"
}

for profile in "${publish_profiles[@]}"; do
    describe_published "$desktop" "$profile"
done

for profile in "${photino_wasm_profiles[@]}"; do
    describe_published "$photino_wasm" "$profile"
done
