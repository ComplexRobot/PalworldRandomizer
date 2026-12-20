# Usage: bash .github/checks/npm_lock_cases.sh, in the build job after the Build step.
# Proves that the Build installs the npm packages of PalworldRandomizer.DomRenderer only as its package-lock.json locks
# them. Runs build.sh once for each case below, each planted alone with sed in the renderer's package.json or
# package-lock.json and undone with git before the next, so each run is an incremental build after an edit. Keeps each
# run's log apart. The cases are:
# - the unchanged files pass;
# - a lock without its closing brace, which is no JSON, fails with the usage error of npm ci that it needs an existing
#     lock;
# - a lock whose first integrity hash has its first two characters swapped fails with the EINTEGRITY error of npm;
# - a stale lock, which leaves out a dependency added to package.json, fails with the usage error of npm ci that
#     package.json and package-lock.json are out of sync, naming the dependency;
# - the restored files pass again, after npm ci failed on the planted ones.
# A failing case exits nonzero and prints the error of npm and the error MSB3073 of MSBuild for the npm ci command.
# Prints each run's log and each case that did not end as it must, and exits 1 when there was one.
set -uo pipefail
logs="$RUNNER_TEMP/npm-lock-cases"
manifest=PalworldRandomizer.DomRenderer/package.json
lock=PalworldRandomizer.DomRenderer/package-lock.json
install_failed='error MSB3073: The command "npm ci [^"]*" exited with code [1-9]'
npm_error='npm (error|ERR!) code'
failures=()
mkdir -p "$logs"

# Records a failure and prints it as an error annotation.
fail() {
    echo "::error::$1"
    failures+=("$1")
}

# Runs build.sh for the case named in the first argument into the case's own log and then undoes the planted change.
# The second argument is pass or fail, and each further argument is an extended regular expression that a line of the
# log must match. Fails a failing case when nothing was planted.
run_case() {
    local name="$1" expected="$2" log status pattern
    shift 2
    log="$logs/$(echo "$name" | tr ' ' '-').log"

    if [ "$expected" = fail ] && git diff --quiet -- "$manifest" "$lock"; then
        fail "$name: planting the case changed nothing"
    fi

    git diff -- "$manifest" "$lock"
    echo "::group::$name"
    bash .github/checks/build.sh > "$log" 2>&1
    status=$?
    cat "$log"
    echo "::endgroup::"
    git checkout -q -- "$manifest" "$lock"
    echo "$name: build.sh exited $status"

    if [ "$expected" = pass ] && [ "$status" -ne 0 ]; then
        fail "$name: build.sh exited $status, not 0"
    elif [ "$expected" = fail ] && [ "$status" -eq 0 ]; then
        fail "$name: build.sh exited 0, not nonzero"
    fi

    for pattern in "$@"; do
        if ! grep -q -E -e "$pattern" "$log"; then
            fail "$name: no line of the log matches $pattern"
        fi
    done
}

run_case "Unchanged files" pass
sed -i '$d' "$lock"
run_case "Lock that is no JSON" fail "$install_failed" "$npm_error EUSAGE" \
    'The `npm ci` command can only install with an existing'
sed -i '0,/"sha512-/s/"sha512-\(.\)\(.\)/"sha512-\2\1/' "$lock"
run_case "Lock with a wrong integrity hash" fail "$install_failed" "$npm_error EINTEGRITY"
sed -i 's/^\(    "devDependencies": {\)$/\1\n        "is-number": "7.0.0",/' "$manifest"
run_case "Stale lock" fail "$install_failed" "$npm_error EUSAGE" \
    'can only install packages when your package\.json and package-lock\.json (or npm-shrinkwrap\.json )?are in sync' \
    'Missing: is-number@7\.0\.0 from lock file'
run_case "Restored files" pass

if [ "${#failures[@]}" -gt 0 ]; then
    echo "::error::${#failures[@]} npm lock cases did not end as they must"
    printf '%s\n' "${failures[@]}"
    exit 1
fi

echo "Every npm lock case passed or failed as it must."
