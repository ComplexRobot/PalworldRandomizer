# Usage: bash .github/checks/macos_jobs_cases.sh, with PyYAML on the PYTHONPATH.
# Runs macos_jobs.py once for each case below, in a folder of the case's own under $RUNNER_TEMP/macos-jobs-cases whose
# .github/workflows holds the workflow tests.yml with the jobs of the case, and keeps each run's log apart. The last
# cases have those jobs in another workflow, beside a tests.yml with one Mac or without any tests.yml. A case that must
# pass exits 0, and a case that must fail exits nonzero, and each prints its line exactly once. The jobs of each case,
# whose names tell its rule, stand at its call. One case has no workflow. Prints each run's log and each case that
# did not end as it must, and exits 1 when there was one.
set -uo pipefail
check="$PWD/.github/checks/macos_jobs.py"
cases_folder="$RUNNER_TEMP/macos-jobs-cases"
checked=macos_jobs.py
rm -rf "$cases_folder"
source .github/checks/cases.sh
tests=.github/workflows/tests.yml
workflow=$tests
passed="1 workflows checked for jobs on a Mac."
limit="The limit is 4 Macs per run."
unknown="cannot tell the system of its runner, runs-on:"
linux='other: {runs-on: ubuntu-latest}'
windows='third: {runs-on: windows-latest}'
mac='mac: {runs-on: macos-latest}'
beside=$mac
three='three: {strategy: {matrix: {part: [1, 2, 3]}}, runs-on: macos-26-intel}'

# Runs the case named in the first argument. The second argument is pass or fail, the third the line that the log must
# hold exactly once, and each further argument is a job of the workflow. Without a job it writes no workflow.
run_case() {
    local name="$1" expected="$2" line="$3" folder check_command log status
    shift 3
    folder="$(case_path "$name")"
    mkdir -p "$folder/.github/workflows"

    if [ "$#" -gt 0 ]; then
        if [ "$workflow" != "$tests" ] && [ -n "$beside" ]; then
            printf '%s\n' 'on: pull_request' 'jobs:' "    $beside" > "$folder/$tests"
        fi

        printf '%s\n' 'on: pull_request' 'jobs:' "${@/#/    }" > "$folder/$workflow"
    fi

    check_command=(run_in "$folder" python -B "$check")
    judge_run "$name" "$expected" "$line"
}

# Runs the case named in the first argument, which must fail because of the count of Macs in the second argument.
over_limit_case() {
    run_case "$1" fail "$workflow: $2. $limit" "${@:3}"
}

# Runs the case named in the first argument, whose job rows has the matrix in the second argument, as YAML. It must fail
# because the check cannot count the Macs of that matrix.
uncounted_case() {
    run_case "$1" fail "$workflow: job rows: cannot count the Macs of its matrix." \
        "rows: {strategy: {matrix: $2}, runs-on: \"\${{ matrix.os }}\"}"
}

# Runs the case named in the first argument, whose job other has the runner in the second argument, as YAML, which the
# check must not resolve and prints as the third argument.
unknown_case() {
    run_case "$1" fail "$workflow: job other: $unknown $3" "$mac" "other: {runs-on: $2}"
}

run_case "No Mac" fail "$workflow: no job asks for a Mac." "$linux" "$windows"
run_case "One Mac beside a matrix of other systems" pass "$passed" "$mac" \
    'other: {strategy: {matrix: {os: [windows-latest], include: [{os: ubuntu-latest}]}}, runs-on: "${{ matrix.os }}"}'
run_case "Four Macs, three of them in a list" pass "$passed" "$linux" "$mac" "$three"
run_case "Four Macs, one of them in a row among other systems" pass "$passed" "$three" \
    'rows: {strategy: {matrix: {include: [{os: windows-latest}, {os: macos-latest}]}}, runs-on: "${{ matrix.os }}"}'
over_limit_case "Five Macs in three jobs" "5 Macs: 1 by mac, 3 by three, 1 by second" "$mac" "$three" \
    'second: {runs-on: macos-26}'
over_limit_case "Five Macs with two rows" "5 Macs: 3 by three, 2 by rows" "$three" \
    'rows: {strategy: {matrix: {include: [{os: macos-15}, {os: macos-26}]}}, runs-on: "${{ matrix.os }}"}'
over_limit_case "Five Macs with a list of runners" "5 Macs: 3 by three, 2 by rows" "$three" \
    'rows: {strategy: {matrix: {os: [macos-15, ubuntu-latest, macos-26]}}, runs-on: "${{ matrix.os }}"}'

for label in macos-latest-large macos-26-xlarge macos-26-intel xcode-27 '[self-hosted, macOS]' \
    '{group: Macs, labels: macos-15-xlarge}'; do
    over_limit_case "Fifth Mac on $label" "5 Macs: 1 by mac, 3 by three, 1 by second" "$mac" "$three" \
        "second: {runs-on: $label}"
done

over_limit_case "Runner through an anchor" "5 Macs: 1 by mac, 1 by second, 3 by three" \
    'mac: {runs-on: &runner macos-latest}' 'second: {runs-on: *runner}' "$three"
uncounted_case "Matrix with two lists" '{os: [macos-latest], part: [1, 2]}'
uncounted_case "Matrix with a list and rows" '{os: [macos-latest], include: [{os: ubuntu-latest}]}'
uncounted_case "Matrix that excludes a Mac" '{os: [macos-latest, macos-26], exclude: [{os: macos-26}]}'
run_case "Mac with a list from an expression" fail "$workflow: job rows: cannot count the Macs of its matrix." \
    'rows: {strategy: {matrix: {part: "${{ fromJSON(inputs.parts) }}"}}, runs-on: macos-latest}'
unknown_case "Runner from an input" '"${{ inputs.os }}"' '${{ inputs.os }}'
unknown_case "Runner from a key that no matrix has" '"${{ matrix.os }}"' '${{ matrix.os }}'
unknown_case "Group without labels" '{group: Macs}' "{'group': 'Macs'}"
unknown_case "Label of no known system" fast-runner fast-runner
run_case "Matrix from an expression" fail "$workflow: job rows: $unknown \${{ matrix.os }}" \
    'rows: {strategy: {matrix: "${{ fromJSON(inputs.rows) }}"}, runs-on: "${{ matrix.os }}"}'
run_case "Call of another workflow" fail "$workflow: job call: $unknown None" \
    'call: {uses: ./.github/workflows/Other.yml}'
run_case "Workflow without a job" fail "::error::No job found in $workflow" '{}'
run_case "No workflow" fail "::error::No workflow found in .github/workflows"
workflow=.github/workflows/Other.yml
run_case "No Mac in another workflow" pass "2 workflows checked for jobs on a Mac." "$linux"
run_case "Mac in another workflow" fail "$workflow: job mac: only tests.yml may ask for a Mac." "$mac"
beside=
run_case "No tests.yml" fail "::error::No tests.yml found in .github/workflows" "$linux"

end_cases "cases of macos_jobs.py" "Every case of macos_jobs.py passed or failed as it must, with its line once."
