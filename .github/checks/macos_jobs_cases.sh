# Usage: bash .github/checks/macos_jobs_cases.sh, with PyYAML on the PYTHONPATH.
# Runs macos_jobs.py once for each case below, in a folder of the case's own under $RUNNER_TEMP/macos-jobs-cases whose
# .github/workflows holds the one workflow mac-tests.yml, or another where a case says so, with the jobs of the case,
# and keeps each run's log apart. A case that must pass exits 0, and a case that must fail exits nonzero, and each
# prints its line exactly once. The jobs of each case, whose names tell its rule, stand at its call. One case has no
# workflow. Prints each run's log and each case that did not end as it must, and exits 1 when there was one.
set -uo pipefail
check="$PWD/.github/checks/macos_jobs.py"
cases_folder="$RUNNER_TEMP/macos-jobs-cases"
checked=macos_jobs.py
rm -rf "$cases_folder"
source .github/checks/cases.sh
workflow=.github/workflows/mac-tests.yml
passed="1 workflows checked for macOS jobs."
limit="The limit is 1 macOS job per run, without a matrix."
unknown="cannot tell the system of its runner, runs-on:"
linux='other: {runs-on: ubuntu-latest}'
windows='third: {runs-on: windows-latest}'
mac='mac: {runs-on: macos-latest}'

# Runs the case named in the first argument. The second argument is pass or fail, the third the line that the log must
# hold exactly once, and each further argument is a job of the workflow. Without a job it writes no workflow.
run_case() {
    local name="$1" expected="$2" line="$3" folder check_command log status
    shift 3
    folder="$(case_path "$name")"
    mkdir -p "$folder/.github/workflows"

    if [ "$#" -gt 0 ]; then
        printf '%s\n' 'on: pull_request' 'jobs:' "${@/#/    }" > "$folder/$workflow"
    fi

    check_command=(run_in "$folder" python -B "$check")
    judge_run "$name" "$expected" "$line"
}

# Runs the case named in the first argument, which must fail because of the macOS jobs that the second argument names.
over_limit_case() {
    run_case "$1" fail "$workflow: macOS jobs: $2. $limit" "${@:3}"
}

# Runs the case named in the first argument, whose job other has the runner in the second argument, as YAML, which the
# check must not resolve and prints as the third argument.
unknown_case() {
    run_case "$1" fail "$workflow: job other: $unknown $3" "$mac" "other: {runs-on: $2}"
}

run_case "One macOS job" pass "$passed" "$linux" "$mac"
run_case "One macOS job beside a matrix of other systems" pass "$passed" "$mac" \
    'other: {strategy: {matrix: {os: [windows-latest], include: [{os: ubuntu-latest}]}}, runs-on: "${{ matrix.os }}"}'
over_limit_case "Two macOS jobs" "mac, second" "$mac" 'second: {runs-on: macos-26}'
over_limit_case "Matrix with two macOS rows" "rows with a matrix" \
    'rows: {strategy: {matrix: {include: [{os: macos-15}, {os: macos-26}]}}, runs-on: "${{ matrix.os }}"}'
over_limit_case "Matrix with one macOS row beside a macOS job" "mac, rows with a matrix" "$mac" \
    'rows: {strategy: {matrix: {os: [ubuntu-latest, macos-latest]}}, runs-on: "${{ matrix.os }}"}'
over_limit_case "macOS job with a matrix of its own" "browsers with a matrix" \
    'browsers: {strategy: {matrix: {browser: [Chrome, Safari]}}, runs-on: macos-latest}'

for label in macos-latest-large macos-26-xlarge macos-26-intel xcode-27 '[self-hosted, macOS]' \
    '{group: Macs, labels: macos-15-xlarge}'; do
    over_limit_case "Second macOS job on $label" "mac, second" "$mac" "second: {runs-on: $label}"
done

over_limit_case "Runner through an anchor" "mac, second" 'mac: {runs-on: &runner macos-latest}' \
    'second: {runs-on: *runner}'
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
workflow=.github/workflows/tests.yml
run_case "tests.yml without a macOS job" pass "$passed" "$linux" "$windows"
run_case "macOS job in tests.yml" fail "$workflow: macOS job mac: only mac-tests.yml may ask for a Mac." "$linux" "$mac"
over_limit_case "Two macOS jobs in tests.yml" "mac, second" "$mac" 'second: {runs-on: macos-26}'
run_case "Intel Mac in tests.yml" pass "$passed" "$linux" 'intel: {runs-on: macos-26-intel}'
run_case "Matrix with an Intel Mac beside another one in tests.yml" pass "$passed" 'intel: {runs-on: macos-15-intel}' \
    'rows: {strategy: {matrix: {include: [{os: windows-latest}, {os: macos-26-intel}]}}, runs-on: "${{ matrix.os }}"}'
over_limit_case "Matrix with an Intel Mac and another Mac in tests.yml" "rows with a matrix" \
    'rows: {strategy: {matrix: {os: [macos-26-intel, macos-26]}}, runs-on: "${{ matrix.os }}"}'
run_case "macOS job beside an Intel Mac in tests.yml" fail \
    "$workflow: macOS job mac: only mac-tests.yml may ask for a Mac." "$mac" 'intel: {runs-on: macos-26-intel}'

for label in macos-latest-large macos-26-xlarge xcode-27 macos-intel macos-26-intel-large \
    '[self-hosted, macOS, macos-26-intel]' '{group: Intel, labels: macos-26}'; do
    run_case "macOS job on $label in tests.yml" fail \
        "$workflow: macOS job mac: only mac-tests.yml may ask for a Mac." "mac: {runs-on: $label}"
done

workflow=.github/workflows/Other.yml
run_case "Intel Mac in another workflow" fail "$workflow: macOS job intel: only mac-tests.yml may ask for a Mac." \
    'intel: {runs-on: macos-26-intel}'

end_cases "cases of macos_jobs.py" "Every case of macos_jobs.py passed or failed as it must, with its line once."
