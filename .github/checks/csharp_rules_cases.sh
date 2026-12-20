# Usage: bash .github/checks/csharp_rules_cases.sh <rule>, in the job of that rule of the csharp-rules tool after the
# tracked text files are listed, where the rule is doc-comments, blank-lines, single-letter-names, one-type-per-file,
# catch-types, type-cycles, method-length, nesting, static-state, qualification, using-directives, operator-placement,
# comments or names. The rule layers has cases of its own in layers_cases.sh.
# Proves that the rule passes on code that follows it and fails on code that breaks it, each failure for that rule at
# its file and line. Writes the rule's control below to PalworldRandomizer.Core/RulesCase.cs, an untracked file that
# the Core project compiles, so that a compilation rule judges it in that project's compilation and a rule that reads
# .editorconfig gets the repo's settings. Then runs csharp_rules.sh once for each case, with RUNNER_TEMP set to a
# folder of its own whose file list names only that file: the control alone, then the control with one change planted
# by sed, or with an .editorconfig file planted beside it whose settings override the repo's. Last comes the case Empty
# input, whose file list names nothing and whose case file is gone. Keeps each run's log apart and deletes the planted
# files after the last run. The cases of each rule are:
# - doc-comments: a class with // comments in place of its /// comment fails at line 6, a private constant without a
#     comment at line 7, and a method whose summary has no text at line 15;
# - blank-lines: a foreach under a comment, with no empty line above the comment, fails at line 13, and an if right
#     after the closing brace of a block at line 19;
# - single-letter-names: the control's for counter, lambda parameter, pattern variable and type parameter of one letter
#     pass, and a local variable of one letter fails at line 11 and a parameter of one letter at line 10;
# - one-type-per-file: the nested type of the control passes, and the same type moved out of the class fails at line
#     11;
# - catch-types: a catch of System.Exception fails at line 15, a catch without a type at line 15, and a catch whose
#     block holds only a comment at line 15;
# - type-cycles: the control's reference from one type to the other passes, and a reference back fails for both types,
#     at lines 6 and 21;
# - method-length: the control's method of 60 lines, counted from its modifier below its attribute and its ///
#     comment through its closing brace, passes, and the same method with an empty line added fails at line 11 with 61
#     lines;
# - nesting: the control's statement at level 3 passes, and a statement at level 4 fails at line 16;
# - static-state: a static field without readonly fails at line 15, and a static property with a private setter at
#     line 20;
# - qualification: the control's this. before a method that a local function hides passes, and a field qualified with
#     this. fails at line 15, a method that nothing hides at line 23 and a value of true for the setting of fields on
#     the file;
# - using-directives: an empty line between two directives fails at line 3, two System directives after another
#     namespace at lines 2 and 3, and a value of true for the setting that separates groups on the file;
# - operator-placement: an && at the end of a line fails at line 10, and a value of end_of_line for the setting on the
#     file;
# - comments and names, which judge nothing: the control passes and appends one record for the file to the output
#     file, and a missing semicolon fails as a syntax error at line 12, column 21.
# Every rule fails on Empty input with the line that says it checked nothing. A case that must pass exits 0 and prints
# no error annotation. A case that must fail exits nonzero, prints each of its lines exactly once and prints no error
# annotation that is not among them. Prints each run's log and each case that did not end as it must, and exits 1 when
# there was one.
set -uo pipefail
rule="$1"
cases="$RUNNER_TEMP/csharp-rules-cases"
logs="$cases/logs"
file=PalworldRandomizer.Core/RulesCase.cs
settings_file=PalworldRandomizer.Core/.editorconfig
records="$cases/records.jsonl"
unsupported="a value the rule does not support; it supports"
output=()
failures=()
mkdir -p "$logs"

# Records a failure and prints it as an error annotation.
fail() {
    echo "::error::$1"
    failures+=("$1")
}

# The error annotation of a run of the rule in which the number of items in the argument failed.
failed() {
    echo "::error::$1 $what $problem"
}

# Runs the rule on the file list in the second argument for the case named in the first argument, into the case's own
# log, and checks how the run ended. The third argument is pass or fail, and each further argument is a line that the
# log must hold exactly once. A case that must pass exits 0 and prints no error annotation. A case that must fail exits
# nonzero and prints no error annotation that is not among its lines.
run_rule() {
    local name="$1" list="$2" expected="$3" log status line count others
    shift 3
    log="$logs/$(echo "$name" | tr ' ' '-').log"
    printf '%s' "$list" > "$cases/files.txt"
    rm -f "$records"
    echo "::group::$name"
    RUNNER_TEMP="$cases" bash .github/checks/csharp_rules.sh "$rule" "${output[@]}" > "$log" 2>&1
    status=$?
    cat "$log"
    echo "::endgroup::"
    echo "$name: the rule $rule exited $status"

    if [ "$expected" = pass ] && [ "$status" -ne 0 ]; then
        fail "$name: the rule $rule exited $status, not 0"
    elif [ "$expected" = fail ] && [ "$status" -eq 0 ]; then
        fail "$name: the rule $rule exited 0, not nonzero"
    fi

    for line in "$@"; do
        count="$(grep -c -F -x -- "$line" "$log")"

        if [ "$count" -ne 1 ]; then
            fail "$name: $count lines read \"$line\", not 1"
        fi
    done

    others="$(grep -E '^::error::' "$log" | grep -v -F -x -f <(printf '%s\n' "$@"))"

    if [ -n "$others" ]; then
        fail "$name: other error annotations than the expected ones: $others"
    fi
}

# Writes the control to the case file and applies the sed script in the second argument to it when that is not empty.
# Writes the third argument, when it is not empty, to an .editorconfig file beside the case file. Then runs the rule on
# a file list that names the case file for the case named in the first argument. A case with no further argument must
# pass, and a case with further arguments must fail and print each of them exactly once.
run_case() {
    local name="$1" edit="$2" settings="$3"
    shift 3
    printf '%s\n' "$control" > "$file"
    rm -f "$settings_file"

    if [ -n "$edit" ]; then
        sed -i "$edit" "$file"

        if [ "$(cat "$file")" = "$control" ]; then
            fail "$name: planting the case changed nothing"
        fi
    fi

    diff <(printf '%s\n' "$control") "$file"

    if [ -n "$settings" ]; then
        printf '%s\n' "$settings" > "$settings_file"
        cat "$settings_file"
    fi

    if [ "$#" -eq 0 ]; then
        run_rule "$name" "$file" pass
    else
        run_rule "$name" "$file" fail "$@"
    fi
}

# Runs the rule with nothing in the file list and no case file, which must fail with the line that says the rule
# checked nothing.
run_empty_case() {
    rm -f "$file" "$settings_file"
    run_rule "Empty input" "" fail "::error::No $what checked"
}

case "$rule" in
    doc-comments)
        what="types and members"
        problem="without a /// documentation comment"
        control="$(cat <<'EOF'
namespace PalworldRandomizer.Core;

/// <summary>
/// The case of the rule doc-comments.
/// </summary>
internal sealed class RulesCase {
    /// <summary>
    /// The count that Count returns.
    /// </summary>
    private const int _count = 1;

    /// <summary>
    /// Returns the count.
    /// </summary>
    public int Count() => _count;
}
EOF
)"
        run_case "Control" "" ""
        run_case "Class with plain comments" '3,5s|^///|//|' "" "$(failed 1)" "$file(6): class RulesCase"
        run_case "Private constant without a comment" '7,9d' "" "$(failed 1)" "$file(7): constant RulesCase._count"
        run_case "Summary without text" '13s|.*|    /// Returns the count of the case.|' "" "$(failed 1)" \
            "$file(15): method RulesCase.Count()"
        ;;
    blank-lines)
        what="statements that open a scoped block"
        problem="without an empty line before them"
        control="$(cat <<'EOF'
namespace PalworldRandomizer.Core;

/// <summary>
/// The case of the rule blank-lines.
/// </summary>
internal static class RulesCase {
    /// <summary>
    /// Adds the positive values, up to ten.
    /// </summary>
    public static int Sum(int[] values) {
        int total = 0;

        // Adds each positive value.
        foreach (int value in values) {
            if (value > 0) {
                total += value;
            }
        }

        if (total > 10) {
            total = 10;
        }

        return total;
    }
}
EOF
)"
        run_case "Control" "" ""
        run_case "Foreach under a comment without an empty line" '12d' "" "$(failed 1)" "$file(13): foreach"
        run_case "If right after a block" '20s/total > 10/total >= 10/' "" "$(failed 1)" "$file(19): if"
        ;;
    single-letter-names)
        what="declared names"
        problem="of a single letter outside the exemptions"
        control="$(cat <<'EOF'
namespace PalworldRandomizer.Core;

/// <summary>
/// The case of the rule single-letter-names.
/// </summary>
internal static class RulesCase {
    /// <summary>
    /// Adds what the function gives for each value, and the count of values for which it gives a positive number.
    /// </summary>
    public static int Sum<T>(T[] values, Func<T, int> measure) {
        int total = 0;

        for (int i = 0; i < values.Length; i++) {
            total += measure(values[i]);
        }

        return total + values.Count(x => measure(x) is int n && n > 0);
    }
}
EOF
)"
        run_case "Control" "" ""
        run_case "Local variable of one letter" 's/\btotal\b/t/g' "" "$(failed 1)" "$file(11): variable t"
        run_case "Parameter of one letter" '10,17s/\bmeasure\b/me/g' "" "$(failed 1)" "$file(10): parameter m"
        ;;
    one-type-per-file)
        what="files"
        problem="with more than one top-level type"
        control="$(cat <<'EOF'
namespace PalworldRandomizer.Core;

/// <summary>
/// The case of the rule one-type-per-file.
/// </summary>
internal sealed class RulesCase {
    /// <summary>
    /// A part of the case, nested in it.
    /// </summary>
    internal sealed class Part { }
}
EOF
)"
        run_case "Control" "" ""
        run_case "Second top-level type" '10s/Part/Piece/' "" "$(failed 1)" "$file(11): 2 top-level types"
        ;;
    catch-types)
        what="catch clauses"
        problem="without a type, of type System.Exception or with an empty block"
        control="$(cat <<'EOF'
namespace PalworldRandomizer.Core;

/// <summary>
/// The case of the rule catch-types.
/// </summary>
internal static class RulesCase {
    /// <summary>
    /// The number that the text holds, or -1 when it holds none.
    /// </summary>
    public static int Parse(string text) {
        int parsed = 0;

        try {
            parsed = int.Parse(text, System.Globalization.CultureInfo.InvariantCulture);
        } catch (FormatException) {
            return -1;
        }

        return parsed;
    }
}
EOF
)"
        run_case "Control" "" ""
        run_case "Catch of System.Exception" '15s/(FormatException)/(OverflowException)/' "" "$(failed 1)" \
            "$file(15): catch clause that catches System.Exception"
        run_case "Catch without a type" '15s/ (FormatException)//' "" "$(failed 1)" \
            "$file(15): catch clause that has no type"
        run_case "Catch with only a comment" '16s|return -1;|// Keeps the number at 0.|' "" "$(failed 1)" \
            "$file(15): catch clause that has an empty block"
        ;;
    type-cycles)
        what="types"
        problem="in a cycle of references"
        group="in a group of 2: PalworldRandomizer.Core.RulesCase, PalworldRandomizer.Core.RulesCasePart"
        control="$(cat <<'EOF'
namespace PalworldRandomizer.Core;

/// <summary>
/// The case of the rule type-cycles.
/// </summary>
internal static class RulesCase {
    /// <summary>
    /// The size that the part could start from.
    /// </summary>
    public const int Base = 1;

    /// <summary>
    /// The size of the part.
    /// </summary>
    public static int Size() => RulesCasePart.Size;
}

/// <summary>
/// The part of the case of the rule type-cycles.
/// </summary>
internal static class RulesCasePart {
    /// <summary>
    /// The size of the part.
    /// </summary>
    public const int Size = 2;
}
EOF
)"
        run_case "Control" "" ""
        run_case "Reference back" '25s/= 2;/= 1 + 1;/' "" "$(failed 2)" \
            "$file(6): PalworldRandomizer.Core.RulesCase $group" \
            "$file(21): PalworldRandomizer.Core.RulesCasePart $group"
        ;;
    method-length)
        what="methods, constructors, accessors and local functions"
        problem="longer than 60 lines"
        control="namespace PalworldRandomizer.Core;

/// <summary>
/// The case of the rule method-length.
/// </summary>
internal static class RulesCase {
    /// <summary>
    /// Adds the numbers from 1 to 57 to the total, in a method of 60 lines.
    /// </summary>
    [System.Diagnostics.Contracts.Pure]
    public static int Sixty(int total) {
$(printf '        total += %d;\n' $(seq 57))
        return total;
    }
}"
        run_case "Control" "" ""
        run_case "Method of 61 lines" '68d; 11G' "" "$(failed 1)" "$file(11): method Sixty is 61 lines"
        ;;
    nesting)
        what="statements"
        problem="deeper than three levels"
        control="$(cat <<'EOF'
namespace PalworldRandomizer.Core;

/// <summary>
/// The case of the rule nesting.
/// </summary>
internal static class RulesCase {
    /// <summary>
    /// The number of positive cells in the rows.
    /// </summary>
    public static int Count(int[][] rows) {
        int count = 0;

        foreach (int[] row in rows) {
            foreach (int cell in row) {
                if (cell > 0) {
                    count++;
                }
            }
        }

        return count;
    }
}
EOF
)"
        run_case "Control" "" ""
        run_case "Statement at level 4" '16s/count++;/count += 1;/' "" "$(failed 1)" "$file(16): level 4"
        ;;
    static-state)
        what="static and constant fields and static properties"
        problem="that can be assigned"
        control="$(cat <<'EOF'
namespace PalworldRandomizer.Core;

/// <summary>
/// The case of the rule static-state.
/// </summary>
internal static class RulesCase {
    /// <summary>
    /// The first value.
    /// </summary>
    private const int _first = 1;

    /// <summary>
    /// The values.
    /// </summary>
    private static readonly int[] _values = [_first];

    /// <summary>
    /// The number of values.
    /// </summary>
    public static int Count { get; } = _values.Length;
}
EOF
)"
        run_case "Control" "" ""
        run_case "Static field without readonly" '15s/static readonly/static/' "" "$(failed 1)" \
            "$file(15): static field _values"
        run_case "Static property with a setter" '20s/Count/Total/' "" "$(failed 1)" \
            "$file(20): static property Count"
        ;;
    qualification)
        what="qualification settings and accesses through this."
        problem="that are missing or unsupported, or whose this. no local or parameter of the same name needs"
        qualified="qualified with this., which dotnet_style_qualification_for_"
        rejects="= false rejects where no local or parameter hides the name"
        control="$(cat <<'EOF'
namespace PalworldRandomizer.Core;

/// <summary>
/// The case of the rule qualification.
/// </summary>
internal sealed class RulesCase {
    /// <summary>
    /// The step that Next adds.
    /// </summary>
    private readonly int _step = 1;

    /// <summary>
    /// Adds the step to the value.
    /// </summary>
    public int Next(int value) => value + _step;

    /// <summary>
    /// Adds one to the value and then the step, where a local function of the same name hides Next.
    /// </summary>
    public int AfterOne(int value) {
        int Next(int start) => start + 1;

        return this.Next(Next(value));
    }
}
EOF
)"
        run_case "Control" "" ""
        run_case "Field qualified with this." '15s/+ _step/+ (_step)/' "" "$(failed 1)" \
            "$file(15): field _step ${qualified}field $rejects"
        run_case "Method that nothing hides qualified with this." '21s/int Next(/int Step(/' "" "$(failed 1)" \
            "$file(23): method Next ${qualified}method $rejects"
        run_case "Unsupported setting" "" $'[*.cs]\ndotnet_style_qualification_for_field = true:warning' \
            "$(failed 1)" \
            "$file: dotnet_style_qualification_for_field = true, $unsupported false"
        ;;
    using-directives)
        what="using settings and using directives"
        problem="that are missing or unsupported, or that follow an empty line or put System after another namespace"
        other="that follows a directive of the same kind that names another namespace"
        control="$(cat <<'EOF'
using System.Globalization;
using System.Text;
using SharpYaml;

namespace PalworldRandomizer.Core;

/// <summary>
/// The case of the rule using-directives.
/// </summary>
internal static class RulesCase {
    /// <summary>
    /// The text of the number in the invariant culture.
    /// </summary>
    public static string Text(int number) => number.ToString(CultureInfo.InvariantCulture);
}
EOF
)"
        run_case "Control" "" ""
        run_case "Empty line between directives" '3s/SharpYaml/SharpYaml.Model/' "" "$(failed 1)" \
            "$file(3): using System.Text; that follows an empty line"
        run_case "System after another namespace" '3d; 1i using SharpYaml;' "" "$(failed 2)" \
            "$file(2): using System.Globalization; $other" "$file(3): using System.Text; $other"
        run_case "Unsupported setting" "" $'[*.cs]\ndotnet_separate_import_directive_groups = true' "$(failed 1)" \
            "$file: dotnet_separate_import_directive_groups = true, $unsupported false"
        ;;
    operator-placement)
        what="operator placement settings and wrapped binary operators"
        problem="that are missing or unsupported, or that end a line above their right operand"
        key=dotnet_style_operator_placement_when_wrapping
        control="$(cat <<'EOF'
namespace PalworldRandomizer.Core;

/// <summary>
/// The case of the rule operator-placement.
/// </summary>
internal static class RulesCase {
    /// <summary>
    /// Whether the value lies between the low and the high bound, both included.
    /// </summary>
    public static bool Within(int value, int low, int high) => value >= low
        && value <= high;
}
EOF
)"
        run_case "Control" "" ""
        run_case "Operator at the end of a line" '11s/<=/</' "" "$(failed 1)" \
            "$file(10): && at the end of a line or on a line of its own, above its right operand"
        run_case "Unsupported setting" "" $'[*.cs]\n'"$key = end_of_line" "$(failed 1)" \
            "$file: $key = end_of_line, $unsupported beginning_of_line"
        ;;
    comments | names)
        if [ "$rule" = comments ]; then
            what="comments"
        else
            what="declared names and string literals"
        fi

        problem="left out of the output file"
        output=("$records")
        control="$(cat <<'EOF'
namespace PalworldRandomizer.Core;

/// <summary>
/// The case of the rules comments and names.
/// </summary>
internal static class RulesCase {
    /// <summary>
    /// Returns the text "one".
    /// </summary>
    public static string One() {
        // Returns the text.
        return "one";
    }
}
EOF
)"
        run_case "Control" "" ""

        if [ "$(wc -l < "$records")" -ne 1 ] || ! grep -q -F "\"Path\":\"$file\"" "$records"; then
            fail "Control: the output file holds not exactly one line, for $file"
        fi

        run_case "Missing semicolon" '12s/"one"/"two"/' "" "::error::1 syntax errors, so the check cannot be trusted" \
            "$file(12,21): error CS1002: ; expected"
        ;;
    *)
        echo "::error::Unknown rule $rule, or a rule without cases here"
        exit 2
        ;;
esac

run_empty_case
rm -f "$file" "$settings_file"

if [ "${#failures[@]}" -gt 0 ]; then
    echo "::error::${#failures[@]} cases of the rule $rule did not end as they must"
    printf '%s\n' "${failures[@]}"
    exit 1
fi

echo "Every case of the rule $rule passed or failed as it must."
