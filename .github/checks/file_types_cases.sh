# Usage: bash .github/checks/file_types_cases.sh, in the File types job of tests.yml.
# Runs file_types.py once for each case below, in a git repo of the case's own under $RUNNER_TEMP/file-types-cases whose
# one commit holds a .gitattributes and the TypeScript files Case.ts, Case.d.ts, Case.mts, Case.cts and Case.tsx in one
# folder, in some cases with the JavaScript files Case.js, Case.mjs and Case.cjs in another, and keeps each run's log
# apart. A case that must pass exits 0 and prints no error annotation, and a case that must fail exits nonzero and
# prints no error annotation but the one it names. The cases of names commit other files in place of the modules.
# Each case prints each line it names exactly once:
# - the files in PalworldRandomizer.DomRenderer/ pass;
# - the files in PalworldRandomizer.Presentation/ fail, each named;
# - the files in PalworldRandomizer.DomRenderer.Tests/, whose name starts with the renderer's, fail, each named;
# - JavaScript files in PalworldRandomizer.Browser/Scripts/ and in PalworldRandomizer.DomRenderer/ fail, each named;
# - a file of each kind that file_names.py judges passes under a name in the casing of its kind and fails under a name
#     in another casing;
# - a folder inside a project, one outside the projects, a Python package, a folder of scripts that is no package and
#     the folder of a project each pass in the casing of their kind and fail in another casing, once for two files;
# - names that file_names.py allows pass, and a name close to each fails;
# - folders that file_names.py allows pass, and a folder with the same name in another place fails.
# Prints each run's log and each case that did not end as it must, and exits 1 when there was one.
set -uo pipefail
check="$PWD/.github/checks/file_types.py"
cases_folder="$RUNNER_TEMP/file-types-cases"
checked=file_types.py
rm -rf "$cases_folder"
source .github/checks/cases.sh
renderer=PalworldRandomizer.DomRenderer/
tauri=PalworldRandomizer.Tauri/
metadata=PalworldRandomizer.Core/Metadata/
profiles=PalworldRandomizer.AppProcess/Properties/PublishProfiles/
identity=(-c user.name="File types cases" -c user.email=file-types-cases@users.noreply.github.com)
attributes='.gitattributes text eol=lf\n*.ts text eol=lf\n*.mts text eol=lf\n*.cts text eol=lf\n*.tsx text eol=lf\n'
attributes+='*.js text eol=lf\n*.mjs text eol=lf\n*.cjs text eol=lf\n'
attributes+='*.py text eol=lf\n*.sh text eol=lf\n*.yml text eol=lf\n*.css text eol=lf\n*.rs text eol=lf\n'
attributes+='*.html text eol=lf\n*.json text eol=lf\n*.toml text eol=lf\n*.props text eol=lf\n*.lock text eol=lf\n'
attributes+='*.pubxml text eol=lf\n*.csproj text eol=lf\n*.slnx text eol=lf\n*.md text eol=lf\n*.txt text eol=lf\n'
attributes+='.gitignore text eol=lf\n.gitkeep text eol=lf\nLICENSE text eol=lf\nlicense text eol=lf\n'
attributes+='*.ico binary\n*.png binary\n*.ttf binary\n'
typescript=(Case.ts Case.d.ts Case.mts Case.cts Case.tsx)
javascript=(Case.js Case.mjs Case.cjs)

# Writes a one-line module to each file that the arguments after the first name, in the folder of repo that the first
# argument names.
write_modules() {
    local folder="$1" file
    shift
    mkdir -p "$repo/$folder"

    for file in "$@"; do
        echo 'export {};' > "$repo/$folder$file"
    done
}

# Makes the folder of a new git repo with the .gitattributes for the case named in the first argument, and sets repo to
# that folder.
start_repo() {
    repo="$(case_path "$1")"
    mkdir -p "$repo"
    printf '%b' "$attributes" > "$repo/.gitattributes"
}

# Commits the files in repo for the case named in the first argument.
commit_repo() {
    if ! { git -C "$repo" init -q && git -C "$repo" add -A && git -C "$repo" "${identity[@]}" commit -q -m Case; }; then
        fail "$1: committing the files of the case failed"
    fi
}

# Commits the .gitattributes and the TypeScript files, in the folder named in the second argument, and the JavaScript
# files, in the folder named in the third argument if the call gives one, to a new git repo for the case named in the
# first argument, and sets repo to that repo's folder.
plant() {
    start_repo "$1"
    write_modules "$2" "${typescript[@]}"

    if [ "$#" -gt 2 ]; then
        write_modules "$3" "${javascript[@]}"
    fi

    commit_repo "$1"
}

# Runs file_types.py in repo.
check_repo() {
    (cd "$repo" && python -B "$check")
}

# Runs file_types.py in repo for the case named in the first argument, into the case's own log. The second argument is
# pass or fail, and each further argument is a line that the log must hold exactly once. Any other error annotation in
# the log fails the case.
run_case() {
    local name="$1" expected="$2" log status others
    shift 2
    run_logged "$name" check_repo
    check_exit "$name" "$expected"
    check_lines "$name" "$@"
    others="$(grep -e '^::error::' "$log" | grep -v -F -x -f <(printf '%s\n' "$@"))"

    if [ -n "$others" ]; then
        fail "$name: other error annotations than the expected ones: $others"
    fi
}

# Plants the TypeScript files in the folder named in the second argument, outside the renderer, for the case named in
# the first argument, and runs it as a failing case that names each file.
outside_case() {
    local file named=()
    plant "$1" "$2"

    for file in "${typescript[@]}"; do
        named+=("$2$file: TypeScript outside $renderer, where TypeScript belongs")
    done

    run_case "$1" fail "6 files outside $renderer checked for TypeScript." \
        "::error::5 TypeScript files outside $renderer, the one project that compiles TypeScript" "${named[@]}"
}

# Plants the TypeScript files in the renderer and the JavaScript files in the folder named in the second argument, for
# the case named in the first argument, and runs it as a failing case that names each JavaScript file.
javascript_case() {
    local file named=()
    plant "$1" "$renderer" "$2"

    for file in "${javascript[@]}"; do
        named+=("$2$file")
    done

    run_case "$1" fail "9 files checked for JavaScript." \
        "::error::3 JavaScript files, where the build compiles every script from TypeScript" "${named[@]}"
}

# Runs a passing case of the kind of file in the first argument, with the file in the third, and a failing case with the
# file in the fourth, each in the folder in the second and beside the .gitattributes, which the check judges too. The
# fifth argument is the casing that the kind must have, PascalCase when the call gives none.
name_cases() {
    local passing="$1 in its casing" failing="$1 in another casing" slashes="${2//[!\/]/}"
    local count="2 files and ${#slashes} folders checked for the casing of their names."
    start_repo "$passing"
    write_modules "$2" "$3"
    commit_repo "$passing"
    run_case "$passing" pass "$count" "Every name of a file or folder has the casing of its kind."
    start_repo "$failing"
    write_modules "$2" "$4"
    commit_repo "$failing"
    run_case "$failing" fail "$count" "::error::1 names of files and folders in the wrong casing" \
        "$2$4: not in ${5:-PascalCase}"
}

# Runs a passing case of the kind of folder in the first argument, with the folder in the third, and a failing case with
# the folder in the fourth. Each holds the file in the second argument and the file CaseNames.json, and the failing case
# names the folder once. The fifth argument is the casing that the kind must have, PascalCase when the call gives none.
folder_cases() {
    local passing="$1 in its place and casing" failing="$1 in another place or casing" slashes="${3//[!\/]/}"
    start_repo "$passing"
    write_modules "$3" "$2" CaseNames.json
    commit_repo "$passing"
    run_case "$passing" pass "3 files and ${#slashes} folders checked for the casing of their names." \
        "Every name of a file or folder has the casing of its kind."
    slashes="${4//[!\/]/}"
    start_repo "$failing"
    write_modules "$4" "$2" CaseNames.json
    commit_repo "$failing"
    run_case "$failing" fail "3 files and ${#slashes} folders checked for the casing of their names." \
        "::error::1 names of files and folders in the wrong casing" "$4: not in ${5:-PascalCase}"
}

plant "TypeScript in the renderer" "$renderer"
run_case "TypeScript in the renderer" pass "6 files checked: 6 declared text, 0 declared binary." \
    "6 files checked for JavaScript." "1 files outside $renderer checked for TypeScript." \
    "No TypeScript file lies outside $renderer."
outside_case "TypeScript in presentation" PalworldRandomizer.Presentation/
outside_case "TypeScript in a folder named like the renderer" PalworldRandomizer.DomRenderer.Tests/
javascript_case "JavaScript in the browser project" PalworldRandomizer.Browser/Scripts/
javascript_case "JavaScript in the renderer" "$renderer"
name_cases "Python script" .github/checks/ case_names.py CaseNames.py snake_case
name_cases "Shell script" .github/checks/ case_names.sh case-names.sh snake_case
name_cases "Workflow" .github/workflows/ case-names.yml case_names.yml kebab-case
name_cases "Style sheet" "${renderer}UI/" CaseNames.css case-names.css
name_cases "Rust file" "${tauri}src/" CaseNames.rs case_names.rs
name_cases "Page" "${renderer}Page/" CaseNames.html case_names.html
name_cases "JSON file" "${tauri}capabilities/" CaseNames.json caseNames.json
name_cases "TOML file" "$tauri" CaseNames.toml case-names.toml
name_cases "Lock file" "$tauri" Cargo.lock cargo.lock
name_cases "YAML file" "$metadata" CaseNames.yml case-names.yml
name_cases "MSBuild file" .github/checks/ CaseNames.props case_names.props
name_cases "Publish profile" "$profiles" Linux.pubxml linux.pubxml
name_cases "Project file" .github/checks/case-names/ CaseNames.csproj case-names.csproj
name_cases "Solution file" "" CaseNames.slnx case-names.slnx
name_cases "Document" "" README.md read-me.md
name_cases "Text file" "${renderer}Pictures/" LICENSE.txt license.txt
name_cases "File without an extension" "" LICENSE license
name_cases "Icon" "${renderer}Pictures/" Icon.ico icon.ico
name_cases "Picture" "${tauri}Pictures/" Splash.png splash.png
name_cases "Font" "${renderer}Fonts/" NotoSansJP.ttf noto-sans-jp.ttf
name_cases "Dictated Python name" .github/checks/cases/ __init__.py __other__.py snake_case
name_cases "Dictated Git name" "" .gitignore .gitkeep
name_cases "Dictated SDK name" "" global.json globals.json
name_cases "Dictated MSBuild name" "" Directory.Build.props Directory.Case.props
name_cases "Dictated npm name" "$renderer" package.json packages.json
name_cases "Dictated Rust name" "${tauri}src/" main.rs mains.rs
name_cases "Dictated Rust tool name" "$tauri" clippy.toml clippy-case.toml
name_cases "Dictated Tauri name" "$tauri" tauri.conf.json tauri.case.json
name_cases "Dictated page name" "${renderer}Page/" index.html indexes.html
name_cases "Dictated system name" "$profiles" macOS.pubxml macos.pubxml
name_cases "Dictated font name" "${renderer}Fonts/" FluentSystemIcons-Regular.ttf FluentSystemIcons-Case.ttf
name_cases "Dictated license name" "${renderer}Fonts/" NotoSansThai-LICENSE.txt NotoSansThai-Case.txt
name_cases "Dictated document name" "" CODING_STANDARDS.md CODING_CASES.md
name_cases "Dictated Cargo path" "${tauri}.cargo/" config.toml configs.toml
name_cases "Cargo path outside its folder" "$tauri" Cargo.toml config.toml
name_cases "Dictated assembly name" "" PalworldRandomizer.Core.csproj PalworldRandomizer.core.csproj
name_cases "Dictated language code" "${metadata}Locales/" zh-Hans.yml chinese.yml
name_cases "Language code outside its folder" "$metadata" Languages.yml en.yml
name_cases "Dictated action name" .github/actions/case-names/ action.yml actions.yml
folder_cases "Folder in a project" CaseNames.css "${renderer}CaseNames/" "${renderer}case-names/"
folder_cases "Folder outside the projects" CaseNames.props .github/checks/case-names/ .github/checks/CaseNames/ \
    kebab-case
folder_cases "Python package" __init__.py .github/checks/case_names/ .github/checks/case-names/ snake_case
folder_cases "Folder of scripts" case_names.py .github/checks/case-names/ .github/checks/case_names/ kebab-case
folder_cases "Folder of a project" CaseNames.css PalworldRandomizer.CaseNames/ PalworldRandomizer.caseNames/
folder_cases "Dictated GitHub folder" CaseNames.props .github/ case-names/.github/ kebab-case
folder_cases "Dictated Cargo folder" config.toml "${tauri}.cargo/" "${renderer}.cargo/"
folder_cases "Dictated source folder" main.rs "${tauri}src/" "${renderer}src/"
folder_cases "Dictated Tauri folder" CaseNames.toml "${tauri}capabilities/" "${renderer}capabilities/"
folder_cases "Dictated .NET folder" CaseNames.css "${renderer}Browser/_framework/" "${renderer}_framework/"

end_cases "cases of file_types.py" \
    "Every case of file_types.py passed or failed as it must, with each of its lines once."
