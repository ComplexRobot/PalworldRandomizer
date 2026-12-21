# Usage: bash .github/checks/compiler_logs.sh <logs folder>
# Builds the nine projects that csharp_project_list.sh names, in Debug as csharp_projects.sh restores and describes them
# and in Release as the workflows build them, and then publishes the desktop host and the Photino host with each of
# their publish profiles as the workflows publish them. Imports compiler_logs.props into each project, so that every
# compile writes its SARIF 2.1 log into the logs folder. Empties the folder and writes the file started into it before
# the first build, so the csharp-rules tool can tell a log of these builds from an older one. In each configuration it
# builds the solution, with its six C# projects and its TypeScript renderer, without reusing earlier output, then the
# services tests and the shell tests, whose builds find the projects they reference already built and newer than their
# own output, and the tool's own project, which refers to no project, without reusing earlier output. Each publish
# compiles only the host it publishes and takes the projects it references from the Release build. Then writes the
# description of each of those compiles into the logs folder, one JSON file each: what MSBuild evaluates, with
# compiler_logs.props imported, for the project's assembly name, build and log path, its language version and
# preprocessor symbols, and its Compile items.
set -euo pipefail
source .github/checks/csharp_project_list.sh
logs="$1"
rm -rf "$logs"
mkdir -p "$logs"
touch "$logs/started"
imported=("-p:CustomAfterMicrosoftCommonTargets=$PWD/.github/checks/compiler_logs.props" "-p:CompilerLogs=$logs")
options=(-tl:off -v:minimal -nologo "${imported[@]}")

# Writes the description of the compile of the project named by the first argument, with the MSBuild properties in the
# other arguments, into the logs folder, named after the project file and those properties' values.
describe_compile() {
    local project="$1" name
    shift
    name="$(basename "$project" .csproj)$(printf '.%s' "${@#*=}").json"
    dotnet msbuild "$project" "${quiet[@]}" "${imported[@]}" -getProperty:AssemblyName -getProperty:CompilerLogBuild \
        -getProperty:CompilerLogFile -getProperty:LangVersion -getProperty:DefineConstants -getItem:Compile "$@" \
        > "$logs/$name"
}

for configuration in Debug Release; do
    build=(-c "$configuration" "${options[@]}")
    dotnet build "$solution" --no-incremental "${build[@]}"

    for project in "${test_projects[@]}"; do
        dotnet build "$project" "${build[@]}"
    done

    dotnet build "$tool" --no-incremental "${build[@]}"

    for project in "${csharp_projects[@]}"; do
        describe_compile "$project" "-p:Configuration=$configuration"
    done
done

# Publishes the desktop host named by the first argument with the profile named by the second and describes its compile.
publish_host() {
    dotnet publish "$1" "-p:PublishProfile=$2" -p:BuildProjectReferences=false "${options[@]}"
    describe_compile "$1" "-p:PublishProfile=$2"
}

for profile in "${publish_profiles[@]}"; do
    publish_host "$desktop" "$profile"
done

for profile in "${photino_wasm_profiles[@]}"; do
    publish_host "$photino_wasm" "$profile"
done
