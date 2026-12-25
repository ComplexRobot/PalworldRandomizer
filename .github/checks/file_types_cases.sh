# Usage: bash .github/checks/file_types_cases.sh
# Runs file_types.py once for each case below, in a git repo of the case's own under $RUNNER_TEMP/file-types-cases whose
# one commit holds a .gitattributes and the TypeScript files Case.ts, Case.d.ts, Case.mts, Case.cts and Case.tsx in one
# folder, in most cases with other files in another, and keeps each run's log apart. A case that must pass exits 0 and
# prints no error annotation, and a case that must fail exits nonzero and prints no error annotation but the one it
# names.
# Each case prints each line it names exactly once:
# - the files in PalworldRandomizer.DomRenderer/ pass beside a file that .gitattributes declares binary;
# - the files in PalworldRandomizer.Core/ fail, each named;
# - the files in PalworldRandomizer.DomRenderer.Tests/, whose name starts with the renderer's, fail, each named;
# - JavaScript files in PalworldRandomizer.Browser/Scripts/ and in PalworldRandomizer.DomRenderer/ fail, each named;
# - a file fails that no line of .gitattributes covers, that is text without eol=lf or that is text=auto;
# - a publish profile fails without PublishProtocol and with a property in its folder, and passes otherwise;
# - a line of .gitattributes that covers every path fails at the two probe paths of each folder.
# Prints each run's log and each case that did not end as it must, and exits 1 when there was one.
set -uo pipefail
check="$PWD/.github/checks/file_types.py"
cases_folder="$RUNNER_TEMP/file-types-cases"
checked=file_types.py
rm -rf "$cases_folder"
source .github/checks/cases.sh
renderer=PalworldRandomizer.DomRenderer/
core=PalworldRandomizer.Core/
probes="probe paths that a catch-all line covers. .gitattributes must name each file type, with no catch-all line"
identity=(-c user.name="File types cases" -c user.email=file-types-cases@users.noreply.github.com)
attributes='.gitattributes text eol=lf\n*.ts text eol=lf\n*.mts text eol=lf\n*.cts text eol=lf\n*.tsx text eol=lf\n'
attributes+='*.js text eol=lf\n*.mjs text eol=lf\n*.cjs text eol=lf\n*.jsx text eol=lf\n*.bin binary\n'
attributes+='*.pubxml text eol=lf\n'
typescript=(Case.ts Case.d.ts Case.mts Case.cts Case.tsx)
javascript=(Case.js Case.mjs Case.cjs Case.jsx)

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

# Commits the .gitattributes and the TypeScript files, in the folder named in the second argument, and the further
# files, in the folder named in the third argument if the call gives them, to a new git repo for the case named in the
# first argument, and sets repo to that repo's folder.
plant() {
    repo="$(case_path "$1")"
    mkdir -p "$repo"
    printf '%b' "$attributes" > "$repo/.gitattributes"
    write_modules "$2" "${typescript[@]}"

    if [ "$#" -gt 2 ]; then
        write_modules "$3" "${@:4}"
    fi

    if ! { git -C "$repo" init -q && git -C "$repo" add -A && git -C "$repo" "${identity[@]}" commit -q -m Case; }; then
        fail "$1: committing the files of the case failed"
    fi
}

# Runs file_types.py in repo for the case named in the first argument, into the case's own log. The second argument is
# pass or fail, and each further argument is a line that the log must hold exactly once. Any other error annotation in
# the log fails the case.
run_case() {
    local name="$1" log status others check_command=(run_in "$repo" python -B "$check")
    judge_run "$@"
    others="$(grep -e '^::error::' "$log" | grep -v -F -x -f <(printf '%s\n' "${@:3}"))"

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
    plant "$1" "$renderer" "$2" "${javascript[@]}"

    for file in "${javascript[@]}"; do
        named+=("$2$file")
    done

    run_case "$1" fail "10 files checked for JavaScript." \
        "::error::4 JavaScript files, where the build compiles every script from TypeScript" "${named[@]}"
}

# Adds the line in the second argument to the .gitattributes for the case named in the first argument, plants the
# TypeScript files in the renderer and the file Case.part in the core, and runs the case as a failing one that reports
# the text in the third argument for that file.
attributes_case() {
    local attributes="$attributes$2\n"
    plant "$1" "$renderer" "$core" Case.part
    run_case "$1" fail "7 files checked: 6 declared text, 0 declared binary." \
        "::error::1 files are not declared text eol=lf or binary" "${core}Case.part: $3"
}

# Plants a publish profile that sets PublishSingleFile and the values in the third argument, for the case named in the
# first argument, and runs it with the further arguments, as run_case takes them.
profile_case() {
    local name="$1" expected="$2" values="<PublishSingleFile>true</PublishSingleFile>$3"
    shift 3
    plant "$name" "$renderer"
    echo "<Project><PropertyGroup>$values</PropertyGroup></Project>" > "$repo/Case.pubxml"
    git -C "$repo" add -A
    git -C "$repo" "${identity[@]}" commit -q -m Profile
    run_case "$name" "$expected" "$@"
}

plant "TypeScript in the renderer" "$renderer" "$core" Case.bin
run_case "TypeScript in the renderer" pass "7 files checked: 6 declared text, 1 declared binary." \
    "7 files checked for JavaScript." "2 files outside $renderer checked for TypeScript." \
    "No TypeScript file lies outside $renderer."
outside_case "TypeScript in the core" "$core"
outside_case "TypeScript in a folder named like the renderer" PalworldRandomizer.DomRenderer.Tests/
javascript_case "JavaScript in the browser project" PalworldRandomizer.Browser/Scripts/
javascript_case "JavaScript in the renderer" "$renderer"
attributes_case "File that no line covers" "" "no line in .gitattributes covers this file"
attributes_case "Text without its line endings" "*.part text" "declared text without eol=lf (eol: unspecified)"
attributes_case "Text by the choice of git" "*.part text=auto" "declared text=auto, not text eol=lf or binary"
profile_case "Profile that sets what it needs" pass "<PublishProtocol>FileSystem</PublishProtocol>" \
    "7 files checked: 7 declared text, 0 declared binary."
profile_case "Profile without its protocol and with a property" fail "<PublishDir>\$(PublishFolder)Case</PublishDir>" \
    "::error::2 values of publish profiles with which Visual Studio publishes wrongly" \
    "Case.pubxml: PublishProtocol is not FileSystem" "Case.pubxml: PublishDir names a property"
probe="a catch-all line covers this path, which names no file type (text: unset)"
attributes="* binary\n$attributes"
plant "Line that covers every path" "$renderer"
run_case "Line that covers every path" fail "6 files checked: 6 declared text, 0 declared binary." \
    "::error::4 $probes" "catch-all-probe.no-file-type: $probe" "catch-all-probe: $probe" \
    "${renderer}catch-all-probe.no-file-type: $probe" "${renderer}catch-all-probe: $probe"
end_cases "cases of file_types.py" \
    "Every case of file_types.py passed or failed as it must, with each of its lines once."
