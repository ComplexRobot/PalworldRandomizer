# Usage: bash .github/checks/rerun_unstarted_cases.sh, in the Re-run of unstarted jobs job of tests.yml.
# Runs rerun_unstarted.sh once for each case below, with a gh of the cases' own that answers from files and prints each
# request that would change something. Each case names the job that the script must re-run, or none.
# Prints each run's log and each case that did not end as it must, and exits 1 when there was one.
set -uo pipefail
cases_folder="$RUNNER_TEMP/rerun-unstarted-cases"
checked=rerun_unstarted.sh
rm -rf "$cases_folder"
source .github/checks/cases.sh
export GH_REPO=owner/repo RUN_ID=7 HEAD_SHA=1111111111111111111111111111111111111111
no_machine="The job was not acquired by Runner of type hosted even after multiple attempts"
by_hand="The run was canceled by @someone."
newer_run="Canceling since a higher priority waiting request for tests exists"
nothing="Every job of run 7 got a machine or was canceled for another reason. Nothing to re-run."
mkdir "$cases_folder/bin"
cat > "$cases_folder/bin/gh" << 'END'
#!/usr/bin/env bash
# Answers gh api from the JSON files in ANSWERS, named by the path of the request, and prints a POST.
shift

if [ "$1" = -X ]; then
    echo "$2 $3"
    exit
elif [ "$1" = --paginate ]; then
    shift
fi

path="${1#repos/owner/repo/}"
jq -r "$3" "$ANSWERS/${path%%\?*}.json"
END
chmod +x "$cases_folder/bin/gh"
export PATH="$cases_folder/bin:$PATH"

# Starts the case named in the first argument, whose run is at the attempt in the second. Its one pull request has the
# state in the third argument, open if left out, and the head in the fourth, HEAD_SHA if left out.
plant() {
    name="$1"
    ANSWERS="$(case_path "$name")"
    RUN_ATTEMPT="$2"
    attempt_jobs=()
    export ANSWERS RUN_ATTEMPT
    mkdir -p "$ANSWERS/actions/runs/7/attempts" "$ANSWERS/commits/$HEAD_SHA" "$ANSWERS/check-runs"
    echo "{\"run_attempt\": $2}" > "$ANSWERS/actions/runs/7.json"
    echo "[{\"state\": \"${3:-open}\", \"head\": {\"sha\": \"${4:-$HEAD_SHA}\"}}]" \
        > "$ANSWERS/commits/$HEAD_SHA/pulls.json"
}

# Adds a job to the case: its ID, attempt, name, conclusion, runner ID, steps, end time and, if it has one, annotation.
job() {
    attempt_jobs[$2]+="${attempt_jobs[$2]:+,}{\"id\": $1, \"run_attempt\": $2, \"name\": \"$3\", \"conclusion\": \"$4\",
        \"runner_id\": $5, \"steps\": $6, \"completed_at\": \"2026-12-22T$7Z\"}"
    mkdir -p "$ANSWERS/check-runs/$1"
    jq -n '$ARGS.positional | map({message: .})' --args "${@:8}" > "$ANSWERS/check-runs/$1/annotations.json"
}

# Runs the case, which must exit 0, print the line in the second argument and re-run only the job whose ID is in the
# first argument, or no job when that is empty.
run_case() {
    local log status posts number

    for number in "${!attempt_jobs[@]}"; do
        mkdir "$ANSWERS/actions/runs/7/attempts/$number"
        echo "{\"jobs\": [${attempt_jobs[$number]}]}" > "$ANSWERS/actions/runs/7/attempts/$number/jobs.json"
    done

    run_logged "$name" bash .github/checks/rerun_unstarted.sh
    check_exit "$name" pass
    check_lines "$name" "$2"
    posts="$(grep '^POST' "$log")"

    if [ "$posts" != "${1:+POST repos/owner/repo/actions/jobs/$1/rerun}" ]; then
        fail "$name: the requests were \"$posts\""
    fi
}

plant "A job without a machine beside a failed job" 1
job 1 1 Windows failure 50 '[{}]' 10:00:00 "Process completed with exit code 1."
job 2 1 macOS cancelled 0 '[]' 10:15:00 "$no_machine"
run_case 2 "Re-ran job 2, macOS, which got no machine."

plant "The second of two jobs without a machine after the first got none again" 2
job 1 1 Desktop cancelled 0 '[]' 10:15:00 "$no_machine"
job 2 1 Platform cancelled 0 '[]' 10:16:00 "$no_machine"
job 3 2 Desktop cancelled 0 '[]' 10:35:00 "$no_machine"
job 4 2 Platform cancelled null '[]' 10:16:00
run_case 4 "Re-ran job 4, Platform, which got no machine."

plant "A job that got a machine in the second attempt" 2
job 1 1 macOS cancelled 0 '[]' 10:15:00 "$no_machine"
job 2 2 macOS success 50 '[{}]' 10:35:00
run_case "" "$nothing"

plant "Jobs canceled by hand" 2
job 1 1 Linux cancelled 0 '[]' 10:15:00 "$by_hand"
job 2 1 macOS cancelled 50 '[{}]' 10:15:00 "$by_hand"
job 3 2 Linux cancelled null '[]' 10:15:00
run_case "" "$nothing"

plant "A job canceled for a newer run" 1
job 1 1 macOS cancelled 0 '[]' 10:15:00 "$newer_run"
run_case "" "$nothing"

plant "A failed job" 1
job 1 1 macOS failure 50 '[{}]' 10:15:00 "Process completed with exit code 1."
run_case "" "$nothing"

plant "A green run" 1
job 1 1 macOS success 50 '[{}]' 10:15:00
run_case "" "$nothing"

plant "A closed pull request" 1 closed
job 1 1 macOS cancelled 0 '[]' 10:15:00 "$no_machine"
run_case "" "No open pull request has the head $HEAD_SHA. Nothing to re-run."

plant "A pull request with a newer head" 1 open 2222222222222222222222222222222222222222
job 1 1 macOS cancelled 0 '[]' 10:15:00 "$no_machine"
run_case "" "No open pull request has the head $HEAD_SHA. Nothing to re-run."

plant "A run that has a newer attempt" 2
job 1 1 macOS cancelled 0 '[]' 10:15:00 "$no_machine"
RUN_ATTEMPT=1
run_case "" "Run 7 is at attempt 2, past attempt 1. Nothing to re-run."

end_cases "cases of rerun_unstarted.sh" "Every case of rerun_unstarted.sh re-ran the job that it must, or none."
