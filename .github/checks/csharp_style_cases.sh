# Usage: bash .github/checks/csharp_style_cases.sh, in the job build of tests.yml, after the Build step if that runs.
# Proves that the Build fails on C# names, opening braces, declaration spacing, hash codes and unused private members
# that break .editorconfig and passes on code that follows it. Writes the control below to
# PalworldRandomizer.Core/StyleCase.cs, an untracked file that the Core project compiles, and runs build.sh once for
# each case: the control alone, then the control with one change planted by sed. Keeps each run's log apart and deletes
# the file after the last run. The cases are:
# - the control, which follows every rule and computes its hash code with HashCode.Combine, passes with no warning or
#     error in StyleCase.cs and no error elsewhere;
# - a private constant named BaseCount fails with IDE1006 at the name;
# - a private field named factor fails with IDE1006 at the name;
# - a method named scale fails with IDE1006 at the name;
# - a parameter named Extra fails with IDE1006 at the name;
# - the opening brace of the class on the next line fails with IDE0055 where the line break before the brace starts;
# - a space before the semicolon of the field declaration of _factor fails with IDE0055 where the space is;
# - a space before the semicolon of the local declaration of product fails with IDE0055 where the space is;
# - a GetHashCode that combines the fields by hand fails with IDE0070 at the name GetHashCode;
# - a private method that nothing calls fails with IDE0051 at its name.
# A failing case exits nonzero, prints its diagnostic as an error at its line and column of StyleCase.cs at least once,
# and prints no other error and no other diagnostic in StyleCase.cs. Each case finds its line in the control by the
# text it changes. Prints each run's log and each case that did not end as it must, and exits 1 when there was one.
set -uo pipefail
cases_folder="$RUNNER_TEMP/csharp-style-cases"
checked=build.sh
source .github/checks/cases.sh
file=PalworldRandomizer.Core/StyleCase.cs
place='[\\/]PalworldRandomizer\.Core[\\/]StyleCase\.cs\('
control="$(cat <<'EOF'
namespace PalworldRandomizer.Core;

/// <summary>
/// Names, opening braces, declaration spacing and a hash code as .editorconfig requires them, for the C# style cases.
/// </summary>
public sealed class StyleCase {
    /// <summary>
    /// The count that Scale multiplies.
    /// </summary>
    private const int _baseCount = 2;

    /// <summary>
    /// The factor that Scale applies.
    /// </summary>
    private readonly int _factor = 3;

    /// <summary>
    /// Multiplies the base count by the factor and by <paramref name="extra"/>.
    /// </summary>
    /// <param name="extra">The further factor.</param>
    /// <returns>The product.</returns>
    public int Scale(int extra) {
        int product = _baseCount * _factor * extra;
        return product;
    }

    /// <summary>
    /// The offset that GetHashCode combines with the factor.
    /// </summary>
    private readonly int _offset = 5;

    /// <inheritdoc/>
    public override int GetHashCode() => HashCode.Combine(_factor, _offset);
}
EOF
)"

# Prints the number of the line of the control that holds the text in the first argument.
control_line() {
    line_of <(printf '%s\n' "$control") "$1"
}

# Writes the control to StyleCase.cs and applies the sed script in the second argument to it when that is not empty.
# Then runs build.sh for the case named in the first argument into the case's own log. The third, fourth and fifth
# arguments are the diagnostic, line and column that a failing case must report, and a passing case leaves them out.
run_case() {
    local name="$1" edit="$2" diagnostic="${3:-}" line="${4:-}" column="${5:-}" log status expected others
    printf '%s' "$control" > "$file"

    if [ -n "$edit" ]; then
        sed -i "$edit" "$file"
        fail_unplanted "$name" cmp -s "$file" <(printf '%s' "$control")
    fi

    diff <(printf '%s\n' "$control") "$file"
    run_logged "$name" bash .github/checks/build.sh
    expected='^$'

    if [ -n "$diagnostic" ]; then
        expected="$place$line,$column\\): error $diagnostic: "
        check_exit "$name" fail

        if ! grep -q -E -e "$expected" "$log"; then
            fail "$name: no error $diagnostic at line $line, column $column of $file"
        fi
    else
        check_exit "$name" pass
    fi

    others="$(grep -E -e "$place" -e ': error [A-Z]+[0-9]+: ' "$log" | grep -v -E -e "$expected")"

    if [ -n "$others" ]; then
        fail "$name: other diagnostics than the expected one: $others"
    fi
}

class_line="$(control_line 'public sealed class StyleCase {')"
constant_line="$(control_line 'private const int _baseCount = 2;')"
field_line="$(control_line 'private readonly int _factor = 3;')"
method_line="$(control_line 'public int Scale(int extra) {')"
local_line="$(control_line 'int product = _baseCount * _factor * extra;')"
hash_line="$(control_line 'public override int GetHashCode()')"
run_case "Control" ""
run_case "Private constant in Pascal case" 's/\b_baseCount\b/BaseCount/g' IDE1006 "$constant_line" 23
run_case "Private field without the underscore" 's/\b_factor\b/factor/g' IDE1006 "$field_line" 26
run_case "Method in camel case" 's/\bScale(/scale(/' IDE1006 "$method_line" 16
run_case "Parameter in Pascal case" 's/\bextra\b/Extra/g' IDE1006 "$method_line" 26
run_case "Opening brace on the next line" "${class_line}s/ {\$/\\n{/" IDE0055 "$class_line" 30
run_case "Space before the semicolon of a field declaration" "${field_line}s/ 3;\$/ 3 ;/" IDE0055 "$field_line" 37
run_case "Space before the semicolon of a local declaration" "${local_line}s/ extra;\$/ extra ;/" IDE0055 \
    "$local_line" 51
run_case "Hash code combined by hand" "${hash_line}"'s/ => HashCode\.Combine(_factor, _offset);$/ {\n'\
'        int hashCode = 339610899;\n'\
'        hashCode = hashCode * -1521134295 + _factor.GetHashCode();\n'\
'        hashCode = hashCode * -1521134295 + _offset.GetHashCode();\n'\
'        return hashCode;\n'\
'    }/' IDE0070 "$hash_line" 25
run_case "Private method that nothing calls" "${class_line}s/\$/\\n    private static int Unused() => 1;\\n/" IDE0051 \
    "$((class_line + 1))" 24
rm -f "$file"
end_cases "C# style cases" "Every C# style case passed or failed as it must."
