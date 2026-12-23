# Usage: bash .github/checks/inline_scripts_cases.sh, with PyYAML for python.
# Runs inline_scripts.py once for each case below, in a folder of the case's own under
# $RUNNER_TEMP/inline-scripts-cases that holds the files of the case, and keeps each run's log apart. A case that must
# pass exits 0, and a case that must fail exits nonzero, and each prints its line exactly once. The files of each case,
# whose names tell its rule, stand at its call. Prints each run's log and each case that did not end as it must, and
# exits 1 when there was one.
set -uo pipefail
check="$PWD/.github/checks/inline_scripts.py"
cases_folder="$RUNNER_TEMP/inline-scripts-cases"
checked=inline_scripts.py
rm -rf "$cases_folder"
source .github/checks/cases.sh
workflow=.github/workflows/tests.yml
second=.github/workflows/second-tests.yml
action=.github/actions/case-action/action.yml
one=$'name: Case\nrun: echo one'
two=$'name: Case\nrun: |\n  echo one\n  echo two'

# Runs inline_scripts.py in the folder of the case.
check_folder() {
    (cd "$folder" && python -B "$check")
}

# Runs the case named in the first argument. The second argument is pass or fail, the third the line that the log must
# hold exactly once, and each further pair of arguments is the path and the text of a file.
run_case() {
    local name="$1" expected="$2" line="$3" folder log status
    shift 3
    folder="$(case_path "$name")"
    mkdir -p "$folder"

    while [ "$#" -gt 0 ]; do
        mkdir -p "$(dirname "$folder/$1")"
        printf '%s\n' "$2" > "$folder/$1"
        shift 2
    done

    run_logged "$name" check_folder
    check_exit "$name" "$expected"
    check_lines "$name" "$line"
}

run_case "One line in each file" pass "3 run: values in 3 files checked." "$workflow" "$one" "$second" "$one" \
    "$action" "$one"
run_case "One line as a literal block" pass "1 run: values in 1 files checked." "$workflow" $'run: |\n  echo one'
run_case "YAML file that is no action" pass "1 run: values in 1 files checked." "$workflow" "$one" \
    .github/actions/case-action/other.yml "$two"

for path in "$workflow" "$second" .github/workflows/third-tests.yaml "$action" \
    .github/actions/group/case-action/action.yaml; do
    run_case "Two lines in $(basename "$path")" fail "$path line 2: 2 lines of script" \
        .github/workflows/first-tests.yml "$one" "$path" "$two"
done

run_case "Folded value" fail "$workflow line 1: 1 lines of script" "$workflow" $'run: >\n  echo one'
run_case "No run value" fail "::error::No run: value found in .github/workflows and .github/actions" \
    "$workflow" "name: Case" "$action" "name: Case"
run_case "No file" fail "::error::No run: value found in .github/workflows and .github/actions"

end_cases "cases of inline_scripts.py" \
    "Every case of inline_scripts.py passed or failed as it must, with its line once."