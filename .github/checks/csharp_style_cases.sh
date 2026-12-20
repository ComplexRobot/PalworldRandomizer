# Usage: bash .github/checks/csharp_style_cases.sh, in the build job after the Build step.
# Proves that the Build fails on C# names, opening braces, declaration spacing and hash codes that break .editorconfig
# and passes on code that follows it. Writes the control below to PalworldRandomizer.Core/StyleCase.cs, an untracked
# file that the Core project compiles, and runs build.sh once for each case: the control alone, then the control with
# one change planted by sed. Keeps each run's log apart and deletes the file after the last run. The cases are:
# - the control, which follows every rule and computes its hash code with HashCode.Combine, passes with no warning or
#     error in StyleCase.cs and no error elsewhere;
# - a private constant named BaseCount fails with IDE1006 at line 10, column 23;
# - a private field named factor fails with IDE1006 at line 15, column 26;
# - a method named scale fails with IDE1006 at line 22, column 16;
# - a parameter named Extra fails with IDE1006 at line 22, column 26;
# - the opening brace of the class on the next line fails with IDE0055 at line 6, column 30, where the line break before
#     the brace starts;
# - a space before the semicolon of the field declaration of _factor fails with IDE0055 at line 15, column 37, where the
#     space is;
# - a space before the semicolon of the local declaration of product fails with IDE0055 at line 23, column 51, where
#     the space is;
# - a GetHashCode that combines the fields by hand fails with IDE0070 at line 33, column 25.
# A failing case exits nonzero, prints its diagnostic as an error at its line and column of StyleCase.cs at least once,
# and prints no other error and no other diagnostic in StyleCase.cs. Prints each run's log and each case that did not
# end as it must, and exits 1 when there was one.
set -uo pipefail
logs="$RUNNER_TEMP/csharp-style-cases"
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
failures=()
mkdir -p "$logs"

# Records a failure and prints it as an error annotation.
fail() {
    echo "::error::$1"
    failures+=("$1")
}

# Writes the control to StyleCase.cs and applies the sed script in the second argument to it when that is not empty.
# Then runs build.sh for the case named in the first argument into the case's own log. The third, fourth and fifth
# arguments are the diagnostic, line and column that a failing case must report, and a passing case leaves them out.
run_case() {
    local name="$1" edit="$2" diagnostic="${3:-}" line="${4:-}" column="${5:-}" log status expected others
    log="$logs/$(echo "$name" | tr ' ' '-').log"
    printf '%s' "$control" > "$file"

    if [ -n "$edit" ]; then
        sed -i "$edit" "$file"

        if [ "$(cat "$file")" = "$control" ]; then
            fail "$name: planting the case changed nothing"
        fi
    fi

    diff <(printf '%s\n' "$control") "$file"
    echo "::group::$name"
    bash .github/checks/build.sh > "$log" 2>&1
    status=$?
    cat "$log"
    echo "::endgroup::"
    echo "$name: build.sh exited $status"
    expected='^$'

    if [ -n "$diagnostic" ]; then
        expected="$place$line,$column\\): error $diagnostic: "

        if [ "$status" -eq 0 ]; then
            fail "$name: build.sh exited 0, not nonzero"
        fi

        if ! grep -q -E -e "$expected" "$log"; then
            fail "$name: no error $diagnostic at line $line, column $column of $file"
        fi
    elif [ "$status" -ne 0 ]; then
        fail "$name: build.sh exited $status, not 0"
    fi

    others="$(grep -E -e "$place" -e ': error [A-Z]+[0-9]+: ' "$log" | grep -v -E -e "$expected")"

    if [ -n "$others" ]; then
        fail "$name: other diagnostics than the expected one: $others"
    fi
}

run_case "Control" ""
run_case "Private constant in Pascal case" 's/\b_baseCount\b/BaseCount/g' IDE1006 10 23
run_case "Private field without the underscore" 's/\b_factor\b/factor/g' IDE1006 15 26
run_case "Method in camel case" 's/\bScale(/scale(/' IDE1006 22 16
run_case "Parameter in Pascal case" 's/\bextra\b/Extra/g' IDE1006 22 26
run_case "Opening brace on the next line" '6s/ {$/\n{/' IDE0055 6 30
run_case "Space before the semicolon of a field declaration" '15s/ 3;$/ 3 ;/' IDE0055 15 37
run_case "Space before the semicolon of a local declaration" '23s/ extra;$/ extra ;/' IDE0055 23 51
run_case "Hash code combined by hand" '33s/ => HashCode\.Combine(_factor, _offset);$/ {\n'\
'        int hashCode = 339610899;\n'\
'        hashCode = hashCode * -1521134295 + _factor.GetHashCode();\n'\
'        hashCode = hashCode * -1521134295 + _offset.GetHashCode();\n'\
'        return hashCode;\n'\
'    }/' IDE0070 33 25
rm -f "$file"

if [ "${#failures[@]}" -gt 0 ]; then
    echo "::error::${#failures[@]} C# style cases did not end as they must"
    printf '%s\n' "${failures[@]}"
    exit 1
fi

echo "Every C# style case passed or failed as it must."
