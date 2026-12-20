# Usage: bash .github/checks/csharp_settings_cases.sh, in its check job after the tracked text files are listed.
# Proves that the rules of the csharp-rules tool that read their settings through EditorConfigSettings.cs, which are
# operator-placement, qualification and using-directives, fail when a setting they pin holds another value or is
# missing. Runs csharp_rules.sh with the rule once for each case below, keeps each run's log apart and undoes the
# planted change before the next. A case edits the root .editorconfig with sed or writes a closer .editorconfig into
# PalworldRandomizer.Core. The qualification and import settings change only in the closer file, so the build of the
# tool under .github/checks reads the root file unchanged and the run judges the rule. The cases are:
# - each of the three rules passes on the settings of the repo;
# - operator-placement fails with dotnet_style_operator_placement_when_wrapping = end_of_line in the root file, and
#     when the root file leaves the key out;
# - operator-placement fails with that key set to end_of_line in the closer file;
# - qualification fails with each of dotnet_style_qualification_for_field, _property, _method and _event set to true in
#     the closer file;
# - using-directives fails with dotnet_separate_import_directive_groups = true in the closer file.
# A failing case exits nonzero and prints the tool's line for the key and value, or for the missing key. In a case of
# the closer file every line that judges a setting names a file of PalworldRandomizer.Core. Prints each run's log and
# each case that did not end as it must, and exits 1 when there was one.
set -uo pipefail
logs="$RUNNER_TEMP/csharp-settings-cases"
config=.editorconfig
closer=PalworldRandomizer.Core/.editorconfig
placement=dotnet_style_operator_placement_when_wrapping
groups=dotnet_separate_import_directive_groups
unsupported="a value the rule does not support"
judged_setting="$unsupported|: no \.editorconfig file sets "
core_file='(^|/)PalworldRandomizer\.Core/'
failures=()
mkdir -p "$logs"

# Records a failure and prints it as an error annotation.
fail() {
    echo "::error::$1"
    failures+=("$1")
}

# Writes the closer .editorconfig, which sets the key in the first argument to the value in the second for the C#
# files of PalworldRandomizer.Core.
write_closer() {
    printf '[*.cs]\n%s = %s:warning\n' "$1" "$2" > "$closer"
}

# Runs csharp_rules.sh with the rule in the second argument for the case named in the first into the case's own log,
# and then undoes the planted change. The third argument is pass or fail. A failing case gives the extended regular
# expression that a line of the log must match in the fourth argument, and closer in the fifth when the case wrote the
# closer file. Fails a failing case when nothing was planted.
run_case() {
    local name="$1" rule="$2" expected="$3" pattern="${4:-}" where="${5:-}" log status outside
    log="$logs/$(echo "$name" | tr ' ' '-').log"

    if [ "$expected" = fail ] && [ ! -e "$closer" ] && git diff --quiet -- "$config"; then
        fail "$name: planting the case changed nothing"
    fi

    git diff -- "$config"

    if [ -e "$closer" ]; then
        cat "$closer"
    fi

    echo "::group::$name"
    bash .github/checks/csharp_rules.sh "$rule" > "$log" 2>&1
    status=$?
    cat "$log"
    echo "::endgroup::"
    git checkout -q -- "$config"
    rm -f "$closer"
    echo "$name: the rule $rule exited $status"

    if [ "$expected" = pass ] && [ "$status" -ne 0 ]; then
        fail "$name: the rule $rule exited $status, not 0"
    elif [ "$expected" = fail ] && [ "$status" -eq 0 ]; then
        fail "$name: the rule $rule exited 0, not nonzero"
    fi

    if [ -n "$pattern" ] && ! grep -q -E -e "$pattern" "$log"; then
        fail "$name: no line of the log matches $pattern"
    fi

    outside="$(grep -E -e "$judged_setting" "$log" | grep -v -E -e "$core_file")"

    if [ "$where" = closer ] && [ -n "$outside" ]; then
        fail "$name: settings judged outside PalworldRandomizer.Core: $outside"
    fi
}

run_case "Operator placement on the settings of the repo" operator-placement pass
run_case "Qualification on the settings of the repo" qualification pass
run_case "Using directives on the settings of the repo" using-directives pass
sed -i "s/^\($placement = \)beginning_of_line/\1end_of_line/" "$config"
run_case "Operator placement at the end of the line" operator-placement fail "$placement = end_of_line, $unsupported"
sed -i "/^$placement = /d" "$config"
run_case "Operator placement left out" operator-placement fail ": no \.editorconfig file sets $placement$"
write_closer "$placement" end_of_line
run_case "Operator placement at the end of the line in a closer file" operator-placement fail \
    "$core_file[^ ]*: $placement = end_of_line, $unsupported" closer

for kind in field property method event; do
    write_closer "dotnet_style_qualification_for_$kind" true
    run_case "Qualification for $kind in a closer file" qualification fail \
        "$core_file[^ ]*: dotnet_style_qualification_for_$kind = true, $unsupported" closer
done

write_closer "$groups" true
run_case "Separate import groups in a closer file" using-directives fail \
    "$core_file[^ ]*: $groups = true, $unsupported" closer

if [ "${#failures[@]}" -gt 0 ]; then
    echo "::error::${#failures[@]} C# settings cases did not end as they must"
    printf '%s\n' "${failures[@]}"
    exit 1
fi

echo "Every C# settings case passed or failed as it must."
