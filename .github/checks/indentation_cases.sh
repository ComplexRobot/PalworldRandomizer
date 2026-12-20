# Usage: bash .github/checks/indentation_cases.sh, in the Indentation job after the tracked text files are listed. Runs
# the indentation check once for each case below, each with its own log, and restores the planted files with git after
# each run:
# - a line indented with a tab at the end of one tracked C#, TypeScript, JSON, YAML, Avalonia XAML, Python, shell and
#     Markdown file fails, and the log names each of those lines exactly once and counts eight problems;
# - the same lines indented with four spaces pass, and the log holds the check's passing line exactly once.
# Prints each run's log and each case that did not end as it must, and exits 1 when there was one.
set -uo pipefail
logs="$RUNNER_TEMP/indentation-cases"
planted=(
    PalworldRandomizer.Core/Localization/ILanguageList.cs
    PalworldRandomizer.DomRenderer/Lint/BlankLineRule.ts
    global.json
    PalworldRandomizer.Core/Metadata/Languages.yml
    PalworldRandomizer.Avalonia/App.axaml
    .github/checks/file_types.py
    .github/checks/format.sh
    README.md
)
failures=()
passed="No tab, and every indentation outside C# and LICENSE is a multiple of four spaces, two in workflow files, or a "
passed+="documentation star one column right of its comment's opening slash."
mkdir -p "$logs"

# Records a failure and prints it as an error annotation.
fail() {
    echo "::error::$1"
    failures+=("$1")
}

# Appends a line that holds the word indented after the indentation in the first argument to every planted file, after
# a line break where the file ends without one, runs the indentation check for the case named in the second argument
# into the case's own log and then restores the planted files. The third argument is pass or fail, and each further
# argument is a line that the log must hold exactly once.
run_case() {
    local indentation="$1" name="$2" expected="$3" log status line count path
    shift 3
    log="$logs/$(echo "$name" | tr ' ' '-').log"

    for path in "${planted[@]}"; do
        if [ -n "$(tail -c 1 "$path")" ]; then
            echo >> "$path"
        fi

        printf '%sindented\n' "$indentation" >> "$path"
    done

    git diff -- "${planted[@]}"
    echo "::group::$name"
    python .github/checks/indentation.py > "$log" 2>&1
    status=$?
    cat "$log"
    echo "::endgroup::"
    git checkout -q -- "${planted[@]}"
    echo "$name: the indentation check exited $status"

    if [ "$expected" = pass ] && [ "$status" -ne 0 ]; then
        fail "$name: the indentation check exited $status, not 0"
    elif [ "$expected" = fail ] && [ "$status" -eq 0 ]; then
        fail "$name: the indentation check exited 0, not nonzero"
    fi

    for line in "$@"; do
        count="$(grep -c -F -x -- "$line" "$log")"

        if [ "$count" -ne 1 ]; then
            fail "$name: $count lines read \"$line\", not 1"
        fi
    done
}

tab_lines=("::error::${#planted[@]} indentation problems")

for path in "${planted[@]}"; do
    tab_lines+=("$path:$(($(grep -c '' "$path") + 1)): tab character: '\\tindented'")
done

run_case $'\t' "Tab indentation" fail "${tab_lines[@]}"
run_case "    " "Space indentation" pass "$passed"

if [ "${#failures[@]}" -ne 0 ]; then
    printf '%s\n' "${failures[@]}"
    exit 1
fi

echo "Every indentation case ended as it must."
