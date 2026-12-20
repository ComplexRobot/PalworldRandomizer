# Usage: bash .github/checks/predefined_types_cases.sh, in the Predefined types job after the tracked text files are
# listed. Runs the rule predefined-types once for each case below. Each case plants its files alone in the folder
# PalworldRandomizer.Core/PredefinedTypeCases, which the core project compiles, and adds its C# files to the file list.
# The folder is removed and the file list restored before the next case, and each run's log is kept apart.
# A case that must pass exits 0 and prints no error annotation. A case that must fail exits nonzero, prints each of its
# lines exactly once and prints no error annotation that is not among them. The cases are:
# - Failures.cs writes Int32 as a field, a local, a parameter and a return type, in a cref, a cast, typeof, a generic
#     argument, an array, a tuple element and an attribute argument, String in String.Empty, and System.IntPtr, and
#     fails on each of these thirteen names;
# - Passes.cs writes keywords, DateTime, nameof(Int32) and IntPtr alone, and Alias.cs a using alias for System.Int32
#     and that alias, and both pass;
# - an .editorconfig file in the folder that sets dotnet_style_predefined_type_for_member_access to false fails
#     Passes.cs on that setting.
# Prints each run's log and each case that did not end as it must, and exits 1 when there was one.
set -uo pipefail
logs="$RUNNER_TEMP/predefined-types-cases"
list="$RUNNER_TEMP/files.txt"
folder=PalworldRandomizer.Core/PredefinedTypeCases
failing="$folder/Failures.cs"
passing="$folder/Passes.cs"
checked_items="predefined type settings and framework type names that are missing or unsupported, or that name a type "
checked_items+="where IDE0049 wants its C# keyword"
declaration_key=dotnet_style_predefined_type_for_locals_parameters_members
access_key=dotnet_style_predefined_type_for_member_access
declaration="names the type int, which $declaration_key = true writes as the keyword"
access="names the type int, which $access_key = true writes as the keyword"
failing_code="$(cat <<'EOF'
/// <summary>Holds framework type names, as in <see cref="Int32"/>.</summary>
public sealed class PredefinedTypeFailures {
    public Int32 Field;

    [System.ComponentModel.DefaultValue(Int32.MaxValue)]
    public Int32 Count(
        Int32 parameter,
        object boxed) {
        Int32 local = parameter;
        string empty = String.Empty;
        int cast = (Int32)boxed;
        Type type = typeof(Int32);
        List<Int32> list = [];
        Int32[] array = [];
        (Int32 First, int Second) pair = (local, cast);
        System.IntPtr pointer = 0;
        return local + empty.Length + type.Name.Length + list.Count + array.Length + pair.First + (int)pointer;
    }
}
EOF
)"
passing_code="$(cat <<'EOF'
/// <summary>Holds keywords and framework type names that IDE0049 leaves alone.</summary>
public static class PredefinedTypePasses {
    public static string Describe(int count, DateTime time, IntPtr pointer) =>
        nameof(Int32) + count + time + pointer + string.Empty + typeof(object).Name;
}
EOF
)"
alias_code="$(cat <<'EOF'
using Number = System.Int32;

/// <summary>Holds a number by a using alias.</summary>
public static class PredefinedTypeAlias {
    public static Number Twice(Number number) => number * 2;
}
EOF
)"
setting_code="$(cat <<EOF
[*.cs]
$access_key = false:warning
EOF
)"
failures=()
mkdir -p "$logs"
cp "$list" "$logs/files.txt"

# Records a failure and prints it as an error annotation.
fail() {
    echo "::error::$1"
    failures+=("$1")
}

# Writes the text in the second argument to the file of the folder named in the first.
plant() {
    mkdir -p "$folder"
    printf '%s\n' "$2" > "$folder/$1"
}

# Runs the rule predefined-types for the case named in the first argument into the case's own log, with the C# files
# of the folder added to the file list, and then removes the folder and restores the list. The second argument is pass
# or fail, and each further argument is a line that the log must hold exactly once. Fails a case when nothing was
# planted.
run_case() {
    local name="$1" expected="$2" log status line count others
    shift 2
    log="$logs/$(echo "$name" | tr ' ' '-').log"

    if [ ! -d "$folder" ]; then
        fail "$name: nothing was planted"
    fi

    find "$folder" -name '*.cs' | sort >> "$list"
    echo "::group::$name"
    diff "$logs/files.txt" "$list"
    bash .github/checks/csharp_rules.sh predefined-types > "$log" 2>&1
    status=$?
    cat "$log"
    echo "::endgroup::"
    rm -r "$folder"
    cp "$logs/files.txt" "$list"
    echo "$name: the rule predefined-types exited $status"

    if [ "$expected" = pass ] && [ "$status" -ne 0 ]; then
        fail "$name: the rule predefined-types exited $status, not 0"
    elif [ "$expected" = fail ] && [ "$status" -eq 0 ]; then
        fail "$name: the rule predefined-types exited 0, not nonzero"
    fi

    for line in "$@"; do
        count="$(grep -c -F -x -- "$line" "$log")"

        if [ "$count" -ne 1 ]; then
            fail "$name: $count lines read \"$line\", not 1"
        fi
    done

    others="$(grep -F -e '::error::' "$log" | grep -v -F -x -f <(printf '%s\n' "$@"))"

    if [ -n "$others" ]; then
        fail "$name: other error annotations than the expected ones: $others"
    fi
}

plant Failures.cs "$failing_code"
run_case "Framework type names" fail "::error::13 $checked_items" \
    "$failing(1): Int32 $access" \
    "$failing(3): Int32 $declaration" \
    "$failing(5): Int32 $access" \
    "$failing(6): Int32 $declaration" \
    "$failing(7): Int32 $declaration" \
    "$failing(9): Int32 $declaration" \
    "$failing(10): String names the type string, which $access_key = true writes as the keyword" \
    "$failing(11): Int32 $declaration" \
    "$failing(12): Int32 $declaration" \
    "$failing(13): Int32 $declaration" \
    "$failing(14): Int32 $declaration" \
    "$failing(15): Int32 $declaration" \
    "$failing(16): System.IntPtr names the type nint, which $declaration_key = true writes as the keyword"
plant Passes.cs "$passing_code"
plant Alias.cs "$alias_code"
run_case "Keywords and names left alone" pass "No $checked_items."
plant Passes.cs "$passing_code"
plant .editorconfig "$setting_code"
run_case "Member access setting false" fail "::error::1 $checked_items" \
    "$passing: $access_key = false, a value the rule does not support; it supports true"

if [ "${#failures[@]}" -gt 0 ]; then
    echo "::error::${#failures[@]} cases of the rule predefined-types did not end as they must"
    printf '%s\n' "${failures[@]}"
    exit 1
fi

echo "Every case of the rule predefined-types passed or failed as it must, with each of its lines once."
