# Usage: bash .github/checks/rerun_unstarted.sh, in rerun-unstarted.yml, with GH_TOKEN, GH_REPO and the RUN_ID,
# RUN_ATTEMPT and HEAD_SHA of a completed run of tests.yml in the environment.
# Re-runs one job of the run that GitHub canceled because no machine picked it up, and with it the jobs that need it.
# GitHub refuses a second re-run while the run is going, so the job that was canceled first goes first, and the next
# one follows when the run completes again. Re-runs nothing when a newer attempt of the run exists or when no open
# pull request has HEAD_SHA as its head.
# A job that got no machine is canceled, has no runner and no steps, and its check run has the annotation in
# not_acquired. A job canceled by a person or by a newer run has another annotation. An attempt also lists the jobs that
# it did not run again, as copies with a new ID, the old name and end time and no annotations, so the annotations are
# read from the first job with that name and end time.
set -euo pipefail
api="repos/$GH_REPO"
not_acquired="The job was not acquired by Runner"
request_seconds=180

# Calls GitHub's API with the arguments of gh api, and fails after request_seconds without a full answer.
github() {
    timeout "$request_seconds" gh api "$@"
}

attempt="$(github "$api/actions/runs/$RUN_ID" --jq .run_attempt)"

if [ "$attempt" != "$RUN_ATTEMPT" ]; then
    echo "Run $RUN_ID is at attempt $attempt, past attempt $RUN_ATTEMPT. Nothing to re-run."
    exit
fi

heads="$(github "$api/commits/$HEAD_SHA/pulls" --jq '.[] | select(.state == "open") | .head.sha')"

if ! grep -q -F -x -- "$HEAD_SHA" <<< "$heads"; then
    echo "No open pull request has the head $HEAD_SHA. Nothing to re-run."
    exit
fi

# Prints the jobs of each attempt of the run. Asks for one attempt at a time in pages of the default size, because
# GitHub answered 502 to larger requests.
all_jobs() {
    local number

    for ((number = 1; number <= RUN_ATTEMPT; number++)); do
        github --paginate "$api/actions/runs/$RUN_ID/attempts/$number/jobs" --jq '.jobs[]' || return
    done
}

# Each line holds the ID of a canceled job of this attempt without a runner and steps, the ID of its first copy and its
# name.
jobs="$(all_jobs | jq -r -s '
    map(select(.conclusion == "cancelled" and .steps == [] and (.runner_id // 0) == 0))
    | group_by([.completed_at, .name])[]
    | sort_by(.run_attempt)
    | select(last.run_attempt == (env.RUN_ATTEMPT | tonumber))
    | [last.id, first.id, last.name]
    | @tsv')"

while IFS=$'\t' read -r job first name; do
    if [ -z "$job" ]; then
        continue
    fi

    messages="$(github "$api/check-runs/$first/annotations" --jq '.[].message')"

    if grep -q -F -- "$not_acquired" <<< "$messages"; then
        github -X POST "$api/actions/jobs/$job/rerun" --silent
        echo "Re-ran job $job, $name, which got no machine."
        exit
    fi
done <<< "$jobs"

echo "Every job of run $RUN_ID got a machine or was canceled for another reason. Nothing to re-run."
