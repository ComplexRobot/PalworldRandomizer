# Usage: bash .github/checks/step_needed.sh <name>, in a job of tests.yml whose checkout holds the merge of the pull
# request and its parents. The name is one that the case below lists, for a row of the job check the row's.
# Tells whether the pull request can change the result of the step with that name, which tests a check of our own with
# planted faults. It can when it changes a file that the pathspecs for the name match: the check and its tests, what
# they are built from, the settings that they read, and the files of the project in which they plant. A change of
# tests.yml or of this script counts for every name, and a name that the case does not list always runs. Prints the
# changed files. When it finds none, it prints the pathspecs and sets the output left-out to yes. In a pathspec, * also
# matches slashes, except after :(glob), and :! leaves files out.
set -euo pipefail
checks=.github/checks
source .github/checks/npm_folder.sh
desktop=PalworldRandomizer.Desktop
core=PalworldRandomizer.Core
projects=(.editorconfig global.json '*.csproj' '*.props' '*.pubxml' '*.slnx' '*.targets')
packages=("$renderer/package.json" "$renderer/package-lock.json" "$renderer/.npmrc" "$checks/npm_folder.sh")
abbreviations="$checks/Abbreviations.txt"
typescript=("${packages[@]}" .editorconfig "$renderer/*tsconfig.json" "$renderer/eslint.config.ts" "$renderer/Lint/"
    "$abbreviations")
libraries=("$checks/cases.sh" "$checks/library_*" "$desktop/deny.toml")
# The checks in Python import each other, and none of them imports those of the running app or test_groups.py.
python=(.editorconfig .gitattributes "$checks/PythonPackages.txt" ":(glob)$checks/*.py" ":!$checks/browser_*"
    ":!$checks/desktop_*" ":!$checks/notices.py" ":!$checks/system_checks.py" ":!$checks/app_changes.py"
    ":!$checks/start_speed.py" ":!$checks/test_groups*")

case "$1" in
    "C# style") files=("${projects[@]}" "$checks/cases.sh" "$checks/csharp_style_cases.sh" "$checks/build.sh") ;;
    "TypeScript rules")
        files=("$checks/typescript_rules.sh" "${typescript[@]}" "$renderer/Notices/JsonValue.ts")
        ;;
    "C# rules")
        files=("${projects[@]}" "$checks/cases.sh" "$checks/csharp-rules/" "$checks/csharp_rules*"
            "$checks/csharp_project_list.sh" "$checks/abbreviations_cases.sh" "$abbreviations"
            "$core/Serializer/TexturePng.cs" "$core/Serializer/StreamSource.cs"
            "$core/PalworldDefinitions/NamePatterns.cs")
        ;;
    Format)
        files=("${python[@]}" "${projects[@]}" "$checks/format.sh" "$checks/csharp_project_list.sh"
            "$checks/csharp-rules/BlankLines.cs")
        ;;
    "Rust format" | "Rust rules" | "Rust names" | "Python rules" | Spelling | "Text format" | Phrases)
        files=("${python[@]}" AGENTS.md global.json "$abbreviations" "$checks/spelling.sh" "$checks/Spelling.toml"
            "$checks/format.sh" "$checks/text_format.sh" "$checks/tool_download.sh" "$checks/run_cases.sh"
            "$checks/csharp-rules/BlankLines.cs" "$core/Metadata/Languages.yml" "$renderer/package-lock.json"
            "$renderer/Lint/TypedRules.ts" "$desktop/*.rs" "$desktop/*.toml")
        ;;
    "File types" | "Publish profiles" | "Inline scripts" | "One macOS job per run")
        files=("${python[@]}" "$checks/cases.sh" "$checks/run_cases.sh" "$checks/file_types_cases.sh"
            "$checks/publish_profiles_cases.sh" "$checks/inline_scripts_cases.sh" "$checks/macos_jobs_cases.sh")
        ;;
    "Groups of tests")
        files=("$checks/test_groups*" "$checks/TestGroups.txt" "$checks/git_command.py" "$checks/report.py"
            "$checks/text_files.py" "$checks/file_kinds.py" "$checks/run_cases.sh")
        ;;
    "Known faults of the npm packages" | "Licenses of the npm packages")
        files=("${libraries[@]}" "${packages[@]}" "$checks/npm_*" "$checks/NpmLicenses.json")
        ;;
    "Known faults of the NuGet packages" | "Licenses of the NuGet packages")
        files=("${libraries[@]}" "${projects[@]}" "$checks/nuget_*" "$checks/NuGetLicenses.json"
            "$checks/csharp_project_list.sh")
        ;;
    "Rust crates")
        files=("$checks/cases.sh" "$checks/crate*" "$checks/library_faults.sh" "$desktop/Cargo.*" "$desktop/*.toml"
            "$desktop/SystemDisk.rs")
        ;;
    "Shared Mac")
        files=("$checks/shared-mac/" .github/workflows/share-macs.yml "$checks/system_checks.py"
            "$checks/test_groups.py" "$checks/git_command.py"
            "$checks/app_changes.py" "$checks/file_kinds.py" "$checks/report.py" "$checks/step_notes.py"
            "$checks/text_files.py" "$checks/base_app_download.sh" "$checks/desktop_crates.sh"
            "$checks/artifact_run.sh" "$checks/CargoFolder.txt")
        ;;
    *)
        echo "$1 runs, because step_needed.sh names no files for it."
        exit
        ;;
esac

files+=(.github/workflows/tests.yml "$checks/step_needed.sh")
changed=$(git diff --name-only HEAD^1 HEAD -- "${files[@]}")

if [[ -n "$changed" ]]; then
    printf '%s\n' "$1 runs, because the pull request changes:" "$changed"
else
    printf '%s\n' "$1 is left out, because the pull request changes none of these files:" "${files[@]}"
    echo "left-out=yes" >> "$GITHUB_OUTPUT"
fi
