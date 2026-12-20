# Usage: bash .github/checks/csharp_style_cases.sh, in the build job after the Build step.
# Proves that the Build fails on C# code that breaks a rule of .editorconfig or a compiler warning and passes on code
# that follows them: names, opening braces, unused names, using directives and the code style preferences whose
# severity is warning. Writes each control below to its own file in PalworldRandomizer.Core, named for its type, an
# untracked file that the Core project compiles. Runs build.sh once on all controls, then once for each failing case,
# on all controls with one change planted by sed in one of them. Keeps each run's log apart and deletes the files after
# the last run.
#
# The control run passes with no warning or error in the files and no error elsewhere. Each run_case line below names a
# failing case, the type whose file it changes, the sed script, the diagnostic and the line, and for some the column. A
# failing case exits nonzero, prints its diagnostic as an error at its line, and column where one is given, at least
# once, and prints no other error and no other diagnostic in the files. ExternalNameCase holds a function of the C
# library that keeps the name the library exports, which the naming rules leave alone because it is extern, and its
# failing case gives the same name to a method of the repo's own. Prints each run's log and each case that did not end
# as it must, and exits 1 when there was one or when no failing case ran.
set -uo pipefail
logs="$RUNNER_TEMP/csharp-style-cases"
folder=PalworldRandomizer.Core
before='[\\/]PalworldRandomizer\.Core[\\/]'
after='\.cs\('
types=()
declare -A controls
failures=()
failing=0
mkdir -p "$logs"

# Adds the C# source in standard input as the control of the type named in the first argument.
control() {
    types+=("$1")
    controls[$1]="$(cat)"
}

control StyleCase <<'EOF'
namespace PalworldRandomizer.Core;

/// <summary>
/// Names and opening braces as .editorconfig requires them, for the C# style cases.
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
    public int Scale(int extra) => _baseCount * _factor * extra;
}
EOF

control UnusedNameCase <<'EOF'
namespace PalworldRandomizer.Core;

/// <summary>
/// A field, a method, a parameter and a local that the code uses, for the cases of unused names and modifiers.
/// </summary>
public sealed class UnusedNameCase {
    /// <summary>
    /// The step that Advance adds twice.
    /// </summary>
    private readonly int _step = 2;

    /// <summary>
    /// Doubles <paramref name="value"/>.
    /// </summary>
    private static int Twice(int value) => value * 2;

    /// <summary>
    /// <paramref name="start"/> plus the step, plus the step again and doubled.
    /// </summary>
    public int Advance(int start) {
        int next = start + _step;
        return Twice(next + _step);
    }
}
EOF

control UsingDirectiveCase <<'EOF'
using System.Text;

namespace PalworldRandomizer.Core;

/// <summary>
/// A using directive that the code needs, outside a file-scoped namespace, for the cases of using directives and
/// namespaces.
/// </summary>
public static class UsingDirectiveCase {
    /// <summary>
    /// A row of <paramref name="count"/> stars.
    /// </summary>
    public static string Stars(int count) => new StringBuilder().Append('*', count).ToString();
}
EOF

control ExternalNameCase <<'EOF'
namespace PalworldRandomizer.Core;

/// <summary>
/// A function of the C library under the name that the library exports, for the case of a name that an outside API
/// dictates.
/// </summary>
public static class ExternalNameCase {
    /// <summary>
    /// The identifier of this process.
    /// </summary>
    [System.Runtime.InteropServices.DllImport("libc")]
    private static extern int getpid();

    /// <summary>
    /// The identifier of this process, from the C library.
    /// </summary>
    public static int ProcessId() => getpid();
}
EOF

control ExpressionBodyCase <<'EOF'
namespace PalworldRandomizer.Core;

/// <summary>
/// Members, a lambda and a local function with expression bodies, for the cases of expression bodies.
/// </summary>
public sealed class ExpressionBodyCase {
    /// <summary>
    /// The values that the members read.
    /// </summary>
    private readonly int[] _values;

    /// <summary>
    /// Starts with three values.
    /// </summary>
    public ExpressionBodyCase() => _values = [1, 2, 3];

    /// <summary>
    /// The number of values.
    /// </summary>
    public int Count => _values.Length;

    /// <summary>
    /// The value at <paramref name="index"/>.
    /// </summary>
    public int this[int index] => _values[index];

    /// <summary>
    /// The first value.
    /// </summary>
    public int First {
        get => _values[0];
        set => _values[0] = value;
    }

    /// <summary>
    /// The sum of the values of both sides.
    /// </summary>
    public static int operator +(ExpressionBodyCase left, ExpressionBodyCase right) => left.Sum() + right.Sum();

    /// <summary>
    /// The sum of the values of <paramref name="source"/>.
    /// </summary>
    public static explicit operator int(ExpressionBodyCase source) => source.Sum();

    /// <summary>
    /// The sum of the values.
    /// </summary>
    public int Sum() => _values.Sum();

    /// <summary>
    /// The values above <paramref name="floor"/>.
    /// </summary>
    public int[] Above(int floor) => [.. _values.Where(value => value > floor)];

    /// <summary>
    /// The values, each times <paramref name="factor"/> plus one.
    /// </summary>
    public int[] Scaled(int factor) {
        return [.. _values.Select(Scale)];

        int Scale(int value) => value * factor + 1;
    }
}
EOF

control PatternCase <<'EOF'
namespace PalworldRandomizer.Core;

/// <summary>
/// Patterns where they apply, for the cases of pattern matching and of the namespace that matches the folder.
/// </summary>
public static class PatternCase {
    /// <summary>
    /// The length of <paramref name="value"/> when it is a string, or zero.
    /// </summary>
    public static int Length(object value) => value is string text ? text.Length : 0;

    /// <summary>
    /// The length of <paramref name="value"/> when it is a string, or minus one.
    /// </summary>
    public static int LengthOrNone(object value) {
        if (value is string text) {
            return text.Length;
        }

        return -1;
    }

    /// <summary>
    /// Whether <paramref name="value"/> is no string.
    /// </summary>
    public static bool IsNoText(object value) => value is not string;

    /// <summary>
    /// Whether <paramref name="digit"/> is one or two.
    /// </summary>
    public static bool IsLow(int digit) => digit is 1 or 2;

    /// <summary>
    /// Whether the message of the inner exception of <paramref name="exception"/> has one letter.
    /// </summary>
    public static bool HasShortInner(Exception exception) => exception is { InnerException.Message.Length: 1 };

    /// <summary>
    /// The word for <paramref name="digit"/>, zero or one.
    /// </summary>
    public static string Word(int digit) => digit switch {
        0 => "zero",
        _ => "one",
    };

    /// <summary>
    /// Whether <paramref name="text"/> is set.
    /// </summary>
    public static bool IsSet(string? text) => text is not null;

    /// <summary>
    /// Whether <paramref name="text"/> is missing.
    /// </summary>
    public static bool IsMissing(string? text) => text is null;

    /// <summary>
    /// Whether <paramref name="value"/> is an empty string.
    /// </summary>
    public static bool IsEmptyText(object value) => value is string { Length: 0 };
}
EOF

control ExpressionCase <<'EOF'
namespace PalworldRandomizer.Core;

/// <summary>
/// Expressions and statements in the forms that the code style prefers, for the cases of those preferences.
/// </summary>
public static class ExpressionCase {
    /// <summary>
    /// <paramref name="text"/>, or an empty string when it is null.
    /// </summary>
    public static string OrEmpty(string? text) => text ?? "";

    /// <summary>
    /// The length of <paramref name="text"/>, or null when it is null.
    /// </summary>
    public static int? LengthOf(string? text) => text?.Length;

    /// <summary>
    /// Zero.
    /// </summary>
    public static int Zero() => default;

    /// <summary>
    /// The last letter of <paramref name="text"/>.
    /// </summary>
    public static char Last(string text) => text[^1];

    /// <summary>
    /// <paramref name="text"/> without its first letter.
    /// </summary>
    public static string Tail(string text) => text[1..];

    /// <summary>
    /// A label with <paramref name="count"/>.
    /// </summary>
    public static string Label(int count) => $"Count {count}";

    /// <summary>
    /// Whether <paramref name="first"/> and <paramref name="second"/> both hold.
    /// </summary>
    public static bool Both(bool first, bool second) => first && second;

    /// <summary>
    /// The first number of <paramref name="pair"/>.
    /// </summary>
    public static int FirstOf((int First, int Second) pair) => pair.First;

    /// <summary>
    /// <paramref name="count"/> and <paramref name="size"/> as a pair.
    /// </summary>
    public static (int count, int size) Pair(int count, int size) => (count, size);

    /// <summary>
    /// The number that <paramref name="text"/> holds, or zero.
    /// </summary>
    public static int Parse(string text) => int.TryParse(text, out int number) ? number : 0;

    /// <summary>
    /// An error with its source set.
    /// </summary>
    public static Exception Labeled() => new InvalidOperationException { Source = "case" };

    /// <summary>
    /// The sum of both numbers of <paramref name="pair"/>.
    /// </summary>
    public static int Total((int First, int Second) pair) {
        (int first, int second) = pair;
        return first + second;
    }

    /// <summary>
    /// <paramref name="count"/> plus two.
    /// </summary>
    public static int Grow(int count) {
        count += 2;
        return count;
    }

    /// <summary>
    /// <paramref name="text"/>, or a word for none when it is null.
    /// </summary>
    public static string Filled(string? text) {
        text ??= "none";
        return text;
    }

    /// <summary>
    /// The length of <paramref name="text"/> plus the length of a message that holds it.
    /// </summary>
    public static int Size(string text) {
        int size = text.Length;
        var error = new InvalidOperationException(text);
        return size + error.Message.Length;
    }

    /// <summary>
    /// <paramref name="value"/>, or zero when it is negative.
    /// </summary>
    public static int Floor(int value) {
        if (value < 0) {
            return 0;
        }

        return value;
    }

    /// <summary>
    /// Whether a new cancellation source starts cancelled.
    /// </summary>
    public static bool StartsCancelled() {
        using CancellationTokenSource source = new();
        return source.IsCancellationRequested;
    }

    /// <summary>
    /// Calls <paramref name="handler"/> when it is set.
    /// </summary>
    public static void Notify(Action? handler) => handler?.Invoke();

    /// <summary>
    /// The distance between <paramref name="low"/> and <paramref name="high"/>.
    /// </summary>
    public static int Gap(int low, int high) {
        if (low > high) {
            (low, high) = (high, low);
        }

        return high - low;
    }

    /// <summary>
    /// Twice <paramref name="value"/>.
    /// </summary>
    public static int Twice(int value) {
        return Double(value);

        static int Double(int number) => number * 2;
    }

    /// <summary>
    /// The numbers of <paramref name="numbers"/> above zero.
    /// </summary>
    public static int[] Positive(int[] numbers) => [.. numbers.Where(static number => number > 0)];

    /// <summary>
    /// Each of <paramref name="numbers"/> doubled.
    /// </summary>
    public static int[] Doubled(int[] numbers) => [.. numbers.Select(Twice)];

    /// <summary>
    /// Each of <paramref name="numbers"/> times its place.
    /// </summary>
    public static int[] Weighted(int[] numbers) => [.. numbers.Select(static (number, place) => number * place)];

    /// <summary>
    /// The name of the generic list type.
    /// </summary>
    public static string ListName() => nameof(List<>);

    /// <summary>
    /// The first primes.
    /// </summary>
    public static int[] Primes() => [2, 3, 5];

    /// <summary>
    /// No numbers.
    /// </summary>
    public static int[] None() => [];

    /// <summary>
    /// A list that holds one.
    /// </summary>
    public static List<int> One() {
        List<int> numbers = [1];
        return numbers;
    }

    /// <summary>
    /// The total length of <paramref name="items"/>, which are strings.
    /// </summary>
    public static int TotalLength(List<object> items) {
        int total = 0;

        foreach (string item in items.Cast<string>()) {
            total += item.Length;
        }

        return total;
    }

    /// <summary>
    /// The bytes of the word PNG in UTF-8.
    /// </summary>
    public static byte[] Png() => "PNG"u8.ToArray();
}
EOF

control InstanceCase <<'EOF'
namespace PalworldRandomizer.Core;

/// <summary>
/// State with the members that the code style prefers, for the cases of locks, object creation, properties, throw
/// expressions and hash codes.
/// </summary>
public sealed class InstanceCase {
    /// <summary>
    /// The lock around the count.
    /// </summary>
    private readonly Lock _gate = new();

    /// <summary>
    /// The random numbers that Roll draws from.
    /// </summary>
    private readonly Random _random = new(1);

    /// <summary>
    /// The name that Rename sets.
    /// </summary>
    private string _name = "";

    /// <summary>
    /// The number of calls to Increment.
    /// </summary>
    private int _count;

    /// <summary>
    /// The most that Roll returns.
    /// </summary>
    public int Limit { get; } = 6;

    /// <summary>
    /// A greeting with the name.
    /// </summary>
    public string Greeting => "Hello " + _name;

    /// <summary>
    /// Adds one to the count and returns it.
    /// </summary>
    public int Increment() {
        lock (_gate) {
            return ++_count;
        }
    }

    /// <summary>
    /// A random number from one to the limit.
    /// </summary>
    public int Roll() => _random.Next(1, Limit + 1);

    /// <summary>
    /// Sets the name to <paramref name="name"/>.
    /// </summary>
    public void Rename(string? name) => _name = name ?? throw new ArgumentException("No name", nameof(name));

    /// <summary>
    /// A hash code of the name and the count.
    /// </summary>
    public override int GetHashCode() => HashCode.Combine(_name, _count);
}
EOF

control PrimaryConstructorCase <<'EOF'
namespace PalworldRandomizer.Core;

/// <summary>
/// A size that a primary constructor takes, for the case of primary constructors.
/// </summary>
public sealed class PrimaryConstructorCase(int size) {
    /// <summary>
    /// The area of a square of the size.
    /// </summary>
    public int Area() => size * size;
}
EOF

control ReadonlyStructCase <<'EOF'
namespace PalworldRandomizer.Core;

/// <summary>
/// A struct that nothing changes after its construction, for the case of read-only structs.
/// </summary>
public readonly struct ReadonlyStructCase(int size) {
    /// <summary>
    /// The length of a side.
    /// </summary>
    public int Size { get; } = size;
}
EOF

control MutableStructCase <<'EOF'
namespace PalworldRandomizer.Core;

/// <summary>
/// A struct with a count that callers set and a member that reads it, for the cases of read-only members and property
/// accessors.
/// </summary>
public struct MutableStructCase {
    /// <summary>
    /// The count.
    /// </summary>
    public int Count { get; set; }

    /// <summary>
    /// Twice the count.
    /// </summary>
    public readonly int Twice() => Count * 2;
}
EOF

all="$before($(IFS='|'; echo "${types[*]}"))$after"

# Records a failure and prints it as an error annotation.
fail() {
    echo "::error::$1"
    failures+=("$1")
}

# Writes every control to its file, and applies the sed script in the third argument to the file of the type named in
# the second argument when that is not empty. Then runs build.sh for the case named in the first argument into the
# case's own log. The fourth, fifth and sixth arguments are the diagnostic, line and column that a failing case must
# report; a failing case may leave out the column, and the control run leaves out all three.
run_case() {
    local name="$1" type="$2" edit="$3" diagnostic="${4:-}" line="${5:-}" column="${6:-}" file log status expected
    local others each
    log="$logs/$(echo "$name" | tr ' ' '-').log"

    for each in "${types[@]}"; do
        printf '%s' "${controls[$each]}" > "$folder/$each.cs"
    done

    if [ -n "$type" ]; then
        file="$folder/$type.cs"
        sed -i "$edit" "$file"

        if [ "$(cat "$file")" = "${controls[$type]}" ]; then
            fail "$name: planting the case changed nothing"
        fi

        diff <(printf '%s\n' "${controls[$type]}") "$file"
    fi

    echo "::group::$name"
    bash .github/checks/build.sh > "$log" 2>&1
    status=$?
    cat "$log"
    echo "::endgroup::"
    echo "$name: build.sh exited $status"
    expected='^$'

    if [ -n "$diagnostic" ]; then
        failing=$((failing + 1))
        expected="$before$type$after$line,${column:-[0-9]+}\\): error $diagnostic: "

        if [ "$status" -eq 0 ]; then
            fail "$name: build.sh exited 0, not nonzero"
        fi

        if ! grep -q -E -e "$expected" "$log"; then
            fail "$name: no error $diagnostic at line $line${column:+, column $column} of $file"
        fi
    elif [ "$status" -ne 0 ]; then
        fail "$name: build.sh exited $status, not 0"
    fi

    others="$(grep -E -e "$all" -e ': error [A-Z]+[0-9]+: ' "$log" | grep -v -E -e "$expected")"

    if [ -n "$others" ]; then
        fail "$name: other diagnostics than the expected one: $others"
    fi
}

# The sed script that turns the expression body at the end of a line into a block that returns it, at the indentation
# of a member.
returned=' => \(.*\);$/ {\n        return \1;\n    }/'

run_case "Control" "" ""
run_case "Private constant in Pascal case" StyleCase 's/\b_baseCount\b/BaseCount/g' IDE1006 10 23
run_case "Private field without the underscore" StyleCase 's/\b_factor\b/factor/g' IDE1006 15 26
run_case "Method in camel case" StyleCase 's/\bScale(/scale(/' IDE1006 22 16
run_case "Parameter in Pascal case" StyleCase 's/\bextra\b/Extra/g' IDE1006 22 26
run_case "Opening brace on the next line" StyleCase '6s/ {$/\n{/' IDE0055 6 30
run_case "Private field that nothing uses" UnusedNameCase '10s/ = 2;/;/; 21s/ + _step;/;/; 22s/ + _step)/)/' CS0169 10
run_case "Private field that nothing reads" UnusedNameCase '21s/ + _step;/;/; 22s/ + _step)/)/' CS0414 10
run_case "Private method that nothing calls" UnusedNameCase '22s/Twice(next + _step)/next + _step/' IDE0051 15
run_case "Parameter that nothing reads" UnusedNameCase '21s/start + _step/_step/' IDE0060 20
run_case "Local that nothing uses" UnusedNameCase '21s/^/        int spare;\n/' CS0168 21
run_case "Local that nothing reads" UnusedNameCase '21s/^/        int spare = 1;\n/' CS0219 21
run_case "Value that nothing reads" UnusedNameCase '22s/^/        next = start;\n/' IDE0059 21
run_case "Member without an accessibility modifier" UnusedNameCase '15s/private //' IDE0040 15
run_case "Modifiers out of order" UnusedNameCase '15s/private static/static private/' IDE0036 15
run_case "Field that could be read-only" UnusedNameCase '10s/readonly //' IDE0044 10
run_case "Using directive that nothing needs" UsingDirectiveCase '13s/=> .*;$/=> count.ToString();/' IDE0005 1
run_case "Using directive inside the namespace" UsingDirectiveCase \
    '1s/.*/namespace PalworldRandomizer.Core;/; 3s/.*/using System.Text;/' IDE0065 3
run_case "Block-scoped namespace" UsingDirectiveCase '3s/;$/ {/; 4,$s/^\(.\)/    \1/; $s/$/\n}/' IDE0161 3
run_case "Outside name on a method of the repo's own" ExternalNameCase \
    '11d; 12s/extern int getpid();/int getpid() => 0;/' IDE1006 11
run_case "Constructor with a block body" ExpressionBodyCase '15s/ => \(.*\);$/ {\n        \1;\n    }/' IDE0021 15
run_case "Property with a get accessor" ExpressionBodyCase '20s/ => \(.*\);$/ { get => \1; }/' IDE0025 20
run_case "Indexer with a get accessor" ExpressionBodyCase '25s/ => \(.*\);$/ { get => \1; }/' IDE0026 25
run_case "Accessor with a block body" ExpressionBodyCase '31s/get => \(.*\);$/get { return \1; }/' IDE0027 31
run_case "Operator with a block body" ExpressionBodyCase "38s/$returned" IDE0024 38
run_case "Conversion operator with a block body" ExpressionBodyCase "43s/$returned" IDE0023 43
run_case "Method with a block body" ExpressionBodyCase "48s/$returned" IDE0022 48
run_case "Lambda with a block body" ExpressionBodyCase \
    '53s/value => value > floor/value => { return value > floor; }/' IDE0053 53
run_case "Local function with a block body" ExpressionBodyCase \
    '61s/ => \(.*\);$/ {\n            return \1;\n        }/' IDE0061 61
run_case "Cast after a type check" PatternCase \
    '10s/value is string text ? text.Length/value is string ? ((string)value).Length/' IDE0038 10
run_case "Null check after as" PatternCase \
    '16s/if (value is string text) {/string? text = value as string;\n\n        if (text != null) {/' IDE0019 16
run_case "Negated type check" PatternCase '26s/value is not string/!(value is string)/' IDE0083 26
run_case "Comparisons joined by or" PatternCase '31s/digit is 1 or 2/digit == 1 || digit == 2/' IDE0078 31
run_case "Nested property patterns" PatternCase \
    '36s/{ InnerException.Message.Length: 1 }/{ InnerException: { Message: { Length: 1 } } }/' IDE0170 36
run_case "Switch statement" PatternCase \
    '41s/ => digit switch {/ {\n        switch (digit) {\n            case 0:\n                return "zero";\n'\
'            default:\n                return "one";\n        }\n    }/; 42,44d' IDE0066 42
run_case "Type check for a null check" PatternCase '49s/text is not null/text is string/' IDE0150 49
run_case "Reference equality with null" PatternCase '54s/text is null/ReferenceEquals(text, null)/' IDE0041 54
run_case "Member access after as" PatternCase \
    '59s/value is string { Length: 0 }/(value as string)?.Length == 0/' IDE0260 59
run_case "Namespace that differs from the folder" PatternCase '1s/Core;/Core.Cases;/' IDE0130 1
run_case "Null check for a fallback" ExpressionCase '10s/text ?? ""/text != null ? text : ""/' IDE0029 10
run_case "Null check for member access" ExpressionCase \
    '15s/text?.Length/text != null ? text.Length : null/' IDE0031 15
run_case "Default with its type" ExpressionCase '20s/default;/default(int);/' IDE0034 20
run_case "Index from the start" ExpressionCase '25s/text\[^1\]/text[text.Length - 1]/' IDE0056 25
run_case "Substring for a range" ExpressionCase '30s/text\[1..\]/text.Substring(1)/' IDE0057 30
run_case "ToString in an interpolation" ExpressionCase '35s/{count}/{count.ToString()}/' IDE0071 35
run_case "Conditional for a Boolean" ExpressionCase '40s/first && second/first ? second : false/' IDE0075 40
run_case "Item name of a named tuple" ExpressionCase '45s/pair.First;/pair.Item1;/' IDE0033 45
run_case "Tuple names that match the values" ExpressionCase \
    '50s/(count, size);/(count: count, size: size);/' IDE0037 50
run_case "Out variable declared before" ExpressionCase \
    '55s/out int number/out number/; 55s/ => \(.*\);$/ {\n        int number;\n        return \1;\n    }/' IDE0018 57
run_case "Properties set after creation" ExpressionCase \
    '60s/ => new InvalidOperationException { Source = "case" };/ {\n        InvalidOperationException error = new();\n'\
'        error.Source = "case";\n        return error;\n    }/' IDE0017 61
run_case "Tuple that could be deconstructed" ExpressionCase \
    '66s/(int first, int second) = pair;/(int First, int Second) both = pair;/; '\
'67s/first + second/both.First + both.Second/' \
    IDE0042 66
run_case "Assignment that repeats its target" ExpressionCase '74s/count += 2;/count = count + 2;/' IDE0054 74
run_case "Null fallback that repeats its target" ExpressionCase \
    '82s/text ??= "none";/text = text ?? "none";/' IDE0074 82
run_case "Var for a built-in type" ExpressionCase '90s/int size/var size/' IDE0008 90
run_case "Type named twice" ExpressionCase '91s/var error/InvalidOperationException error/' IDE0007 91
run_case "If without braces" ExpressionCase '99s/ {$//; 101d' IDE0011 99
run_case "Using statement with a block" ExpressionCase \
    '110s/using \(.*\);$/using (\1) {/; 111s/^/    /; 111s/$/\n        }/' IDE0063 110
run_case "Delegate called after a null check" ExpressionCase \
    '117s/ => handler?.Invoke();/ {\n        if (handler != null) {\n            handler();\n'\
'        }\n    }/' IDE1005 118
run_case "Swap through a local" ExpressionCase \
    '124s/(low, high) = (high, low);/int spare = low;\n            low = high;\n            high = spare;/' IDE0180 124
run_case "Local function that could be static" ExpressionCase '136s/static //' IDE0062 136
run_case "Lambda in a local" ExpressionCase \
    '134s/.*/        Func<int, int> doubled = static number => number * 2;\n        return doubled(value);/; 135,136d' \
    IDE0039 134
run_case "Lambda that could be static" ExpressionCase '142s/static number/number/' IDE0320 142
run_case "ToArray after a query" ExpressionCase '142s/\[\.\. \(.*\)\];$/\1.ToArray();/' IDE0305 142
run_case "Lambda that calls a method" ExpressionCase \
    '147s/Select(Twice)/Select(static number => Twice(number))/' IDE0200 147
run_case "Lambda with parameter types" ExpressionCase '152s/(number, place)/(int number, int place)/' IDE0350 152
run_case "Type argument in nameof" ExpressionCase '157s/List<>/List<int>/' IDE0340 157
run_case "Array creation" ExpressionCase '162s/\[2, 3, 5\]/new[] { 2, 3, 5 }/' IDE0300 162
run_case "Empty array call" ExpressionCase '167s/\[\]/Array.Empty<int>()/' IDE0301 167
run_case "Adds after creation" ExpressionCase '173s/\[1\];/new();\n        numbers.Add(1);/' IDE0028 173
run_case "Foreach with a hidden cast" ExpressionCase '183s/items.Cast<string>()/items/' IDE0220 183
run_case "Bytes of a UTF-8 string" ExpressionCase '193s/"PNG"u8.ToArray()/new byte[] { 80, 78, 71 }/' IDE0230 193
run_case "Lock on an object" InstanceCase '11s/Lock _gate/object _gate/' IDE0330 11
run_case "Creation that names its type" InstanceCase '16s/new(1)/new Random(1)/' IDE0090 16
run_case "Property that wraps a field" InstanceCase \
    '31s|public int Limit { get; } = 6;|private readonly int _limit = 6;\n\n    /// <summary>\n'\
'    /// The most that Roll returns.\n    /// </summary>\n    public int Limit => _limit;|' IDE0032 31
run_case "Null check that throws before an assignment" InstanceCase \
    '55s/ => _name = name ?? throw \(.*\);$/ {\n        if (name is null) {\n            throw \1;\n        }\n\n'\
'        _name = name;\n    }/' IDE0016 57
run_case "Hash code computed by hand" InstanceCase \
    '60s/ => HashCode.Combine(_name, _count);/ {\n        int hashCode = -1817952719;\n'\
'        hashCode = hashCode * -1521134295 + _name.GetHashCode();\n'\
'        hashCode = hashCode * -1521134295 + _count.GetHashCode();\n        return hashCode;\n    }/' IDE0070 60
run_case "Constructor that sets a field" PrimaryConstructorCase \
    '6s/(int size)//; 6s|$|\n    /// <summary>\n    /// The length of a side.\n    /// </summary>\n'\
'    private readonly int _size;\n\n    /// <summary>\n    /// Takes the length of a side.\n    /// </summary>\n'\
'    public PrimaryConstructorCase(int size) => _size = size;\n|; 10s/size \* size/_size * _size/' IDE0290 15
run_case "Struct that could be read-only" ReadonlyStructCase '6s/readonly //' IDE0250 6
run_case "Struct member that could be read-only" MutableStructCase '16s/readonly //' IDE0251 16
run_case "Accessors that only use the field" MutableStructCase \
    '11s/{ get; set; }/{ get => field; set => field = value; }/' IDE0360 11

for each in "${types[@]}"; do
    rm -f "$folder/$each.cs"
done

if [ "$failing" -eq 0 ]; then
    fail "No failing case ran"
fi

if [ "${#failures[@]}" -gt 0 ]; then
    echo "::error::${#failures[@]} C# style cases did not end as they must"
    printf '%s\n' "${failures[@]}"
    exit 1
fi

echo "Every C# style case passed or failed as it must."
