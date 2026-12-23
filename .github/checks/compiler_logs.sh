# Usage: bash .github/checks/compiler_logs.sh <logs folder>
# Builds the six C# projects and the TypeScript renderer that csharp_project_list.sh names, in Debug as
# csharp_projects.sh restores and describes them and in Release as the workflows build them, and then publishes the
# app's process with each publish profile as the workflows publish it. Imports compiler_logs.props into each project, so
# that every compile writes its SARIF 2.1 log into the logs folder. Empties the folder and writes the file started into
# it before the first build, so the csharp-rules tool can tell a log of these builds from an older one. In each
# configuration it builds the solution, with its four C# projects and its TypeScript renderer, without reusing earlier
# output, then the services tests, whose build finds the projects they reference already built and newer than its own
# output, and the tool's own project, which refers to no project, without reusing earlier output. Each publish compiles
# only the app's process itself, leaves out its Rust host and takes the projects it references from the Release build.
# Then writes the description of each of those compiles into the logs folder, one JSON file each: what MSBuild
# evaluates, with compiler_logs.props imported, for the project's assembly name, build and log path, its language
# version and preprocessor symbols, and its Compile items.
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
    dotnet build "$services_tests" "${build[@]}"
    dotnet build "$tool" --no-incremental "${build[@]}"

    for project in "${csharp_projects[@]}"; do
        describe_compile "$project" "-p:Configuration=$configuration"
    done
done

for profile in "${publish_profiles[@]}"; do
    dotnet publish "$app_process" "-p:PublishProfile=$profile" -p:BuildProjectReferences=false -p:PublishHost=false \
        "${options[@]}"
    describe_compile "$app_process" "-p:PublishProfile=$profile"
done
