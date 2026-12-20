# Usage: bash .github/checks/file_types_cases.sh, in the File types job of tests.yml.
# Runs file_types.py once for each case below, in a git repo of the case's own under $RUNNER_TEMP/file-types-cases whose
# one commit holds a .gitattributes and the TypeScript files Case.ts, Case.d.ts, Case.mts, Case.cts and Case.tsx in one
# folder, and keeps each run's log apart. A case that must pass exits 0 and prints no error annotation, and a case that
# must fail exits nonzero and prints no error annotation but the one it names. Each case prints each line it names
# exactly once:
# - the files in PalworldRandomizer.DomRenderer/ pass;
# - the files in PalworldRandomizer.Presentation/ fail, each named;
# - the files in PalworldRandomizer.DomRenderer.Tests/, whose name starts with the renderer's, fail, each named.
# Prints each run's log and each case that did not end as it must, and exits 1 when there was one.
set -uo pipefail
check="$PWD/.github/checks/file_types.py"
cases="$RUNNER_TEMP/file-types-cases"
renderer=PalworldRandomizer.DomRenderer/
identity=(-c user.name="File types cases" -c user.email=file-types-cases@users.noreply.github.com)
attributes='.gitattributes text eol=lf\n*.ts text eol=lf\n*.mts text eol=lf\n*.cts text eol=lf\n*.tsx text eol=lf\n'
typescript=(Case.ts Case.d.ts Case.mts Case.cts Case.tsx)
failures=()
rm -rf "$cases"

# Records a failure and prints it as an error annotation.
fail() {
    echo "::error::$1"
    failures+=("$1")
}

# Commits the .gitattributes and the TypeScript files, in the folder named in the second argument, to a new git repo
# for the case named in the first argument, and sets repo to that repo's folder.
plant() {
    local file
    repo="$cases/$(echo "$1" | tr ' ' '-')"
    mkdir -p "$repo/$2"
    printf '%b' "$attributes" > "$repo/.gitattributes"

    for file in "${typescript[@]}"; do
        echo 'export {};' > "$repo/$2$file"
    done

    if ! { git -C "$repo" init -q && git -C "$repo" add -A && git -C "$repo" "${identity[@]}" commit -q -m Case; }; then
        fail "$1: committing the files of the case failed"
    fi
}

# Runs file_types.py in repo for the case named in the first argument, into the case's own log. The second argument is
# pass or fail, and each further argument is a line that the log must hold exactly once. Any other error annotation in
# the log fails the case.
run_case() {
    local name="$1" expected="$2" log="$repo.log" status line count others
    shift 2
    echo "::group::$name"
    (cd "$repo" && python -B "$check") > "$log" 2>&1
    status=$?
    cat "$log"
    echo "::endgroup::"
    echo "$name: file_types.py exited $status"

    if [ "$expected" = pass ] && [ "$status" -ne 0 ]; then
        fail "$name: file_types.py exited $status, not 0"
    elif [ "$expected" = fail ] && [ "$status" -eq 0 ]; then
        fail "$name: file_types.py exited 0, not nonzero"
    fi

    for line in "$@"; do
        count="$(grep -c -F -x -- "$line" "$log")"

        if [ "$count" -ne 1 ]; then
            fail "$name: $count lines read \"$line\", not 1"
        fi
    done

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

plant "TypeScript in the renderer" "$renderer"
run_case "TypeScript in the renderer" pass "6 files checked: 6 declared text, 0 declared binary." \
    "5 files of $renderer checked for JavaScript." "1 files outside $renderer checked for TypeScript." \
    "No TypeScript file lies outside $renderer."
outside_case "TypeScript in presentation" PalworldRandomizer.Presentation/
outside_case "TypeScript in a folder named like the renderer" PalworldRandomizer.DomRenderer.Tests/

if [ "${#failures[@]}" -gt 0 ]; then
    echo "::error::${#failures[@]} cases of file_types.py did not end as they must"
    printf '%s\n' "${failures[@]}"
    exit 1
fi

echo "Every case of file_types.py passed or failed as it must, with each of its lines once."
