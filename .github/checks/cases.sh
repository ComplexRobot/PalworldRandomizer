# What the scripts share that run the cases of a check and source this file. Before it sources this file, a script sets
# cases_folder to the folder of its runs' logs, and before its first case checked to what its cases run, as the lines
# below name it. Creates that folder. The functions record each case that does not end as it must, and end_cases reports
# them last.
failures=()
pause=planted-case
mkdir -p "$cases_folder"

# Records a failure and prints it as an error annotation.
fail() {
    echo "::error::$1"
    failures+=("$1")
}

# Prints the path in cases_folder named after the case named in the first argument, with a hyphen for each space.
case_path() {
    echo "$cases_folder/$(echo "$1" | tr ' ' '-')"
}

# Prints the number of the last line of the file in the first argument that holds the text in the second.
line_of() {
    grep -n -F -- "$2" "$1" | tail -n 1 | cut -d : -f 1
}

# Fails the case named in the first argument when the command after it, which compares the planted files with what
# they held before, exits 0 because they are the same.
fail_unplanted() {
    local name="$1"
    shift

    if "$@"; then
        fail "$name: planting the case changed nothing"
    fi
}

# Runs the command after the first argument, the name of the case, into the case's own log, the case's path with .log
# added, in a group of the job's output. Prints the log and the exit status. GitHub reads no annotation from the log, so
# that the run shows no planted fault as one of the project. Sets log to the log's path and status to the exit status,
# so a caller that declares both local keeps them.
run_logged() {
    local name="$1"
    shift
    log="$(case_path "$name").log"
    echo "::group::$name"
    "$@" > "$log" 2>&1
    status=$?
    echo "::stop-commands::$pause"
    cat "$log"
    # Ends a log that stops within a line, because GitHub reads the next command only at the start of a line.
    echo
    echo "::$pause::"
    echo "::endgroup::"
    echo "$name: $checked exited $status"
}

# Fails the case named in the first argument when status is not what the second argument asks for: 0 for pass and
# nonzero for fail.
check_exit() {
    if [ "$2" = pass ] && [ "$status" -ne 0 ]; then
        fail "$1: $checked exited $status, not 0"
    elif [ "$2" = fail ] && [ "$status" -eq 0 ]; then
        fail "$1: $checked exited 0, not nonzero"
    fi
}

# Fails the case named in the first argument for each further argument that the file at log does not hold exactly once
# as a whole line.
check_lines() {
    local name="$1" line count
    shift

    for line in "$@"; do
        count="$(grep -c -F -x -- "$line" "$log")"

        if [ "$count" -ne 1 ]; then
            fail "$name: $count lines read \"$line\", not 1"
        fi
    done
}

# Runs the command after the first argument in the folder that the first argument names.
run_in() {
    (cd "$1" && "${@:2}")
}

# Runs the command in the array check_command with run_logged for the case named in the first argument. Then judges the
# run with check_exit by the second argument, pass or fail, and with check_lines by the further arguments. Sets log and
# status as run_logged does.
judge_run() {
    local name="$1" expected="$2"
    shift 2
    run_logged "$name" "${check_command[@]}"
    check_exit "$name" "$expected"
    check_lines "$name" "$@"
}

# Runs the case named in the first argument, planted in the tracked files of the array planted: fails it when git
# shows no change to them, unless the third argument is clean, shows the change, runs and judges the command in the
# array check_command with judge_run by the second argument and those after the third, and undoes the change with git.
# Sets log and status as run_logged does.
run_planted_case() {
    local name="$1" expected="$2" state="$3"
    shift 3

    if [ "$state" != clean ]; then
        fail_unplanted "$name" git diff --quiet -- "${planted[@]}"
    fi

    git diff -- "${planted[@]}"
    judge_run "$name" "$expected" "$@"
    git checkout -q -- "${planted[@]}"
}

# Prints each recorded failure under an error annotation that counts them as the first argument, the cases that did
# not end as they must, names them, and exits 1. Prints the second argument when it recorded none.
end_cases() {
    if [ "${#failures[@]}" -gt 0 ]; then
        echo "::error::${#failures[@]} $1 did not end as they must"
        printf '%s\n' "${failures[@]}"
        exit 1
    fi

    echo "$2"
}
