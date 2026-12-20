using System.Text;

namespace PalworldRandomizer.Core.ReviewTrial;

/// <summary>
/// Review trial of the code style preferences of .editorconfig. Each member breaks one preference.
/// </summary>
public sealed class StyleTrial {
    /// <summary>
    /// A field that only its initializer writes.
    /// </summary>
    private int _counter = 1;

    /// <summary>
    /// A holder made with its type named twice.
    /// </summary>
    private readonly Holder _holder = new Holder();

    /// <summary>
    /// The size behind a property.
    /// </summary>
    private readonly int _size = 1;

    /// <summary>
    /// The object that a lock statement locks.
    /// </summary>
    private readonly object _gate = new();

    /// <summary>
    /// The value that both accessors use.
    /// </summary>
    private int _both;

    /// <summary>
    /// The size.
    /// </summary>
    public int Size => _size;

    /// <summary>
    /// One, with a block getter.
    /// </summary>
    public int One {
        get { return 1; }
    }

    /// <summary>
    /// A value with block accessors.
    /// </summary>
    public int Both {
        get { return _both; }
        set { _both = value * 2; }
    }

    /// <summary>
    /// A property whose accessors only pass the field through.
    /// </summary>
    public int Simple {
        get => field;
        set => field = value;
    }

    /// <summary>
    /// The index plus the counter.
    /// </summary>
    public int this[int index] {
        get { return index + _counter; }
    }

    /// <summary>
    /// The counter.
    /// </summary>
    int Missing() => _counter;

    /// <summary>
    /// The counter through Missing.
    /// </summary>
    public int UseMissing() => Missing() + _holder.Value;

    /// <summary>
    /// The text, or none.
    /// </summary>
    public static string Coalesce(string? text) => text != null ? text : "none";

    /// <summary>
    /// The text, or none, by assignment.
    /// </summary>
    public static string CoalesceAssign(string? text) {
        text = text ?? "none";
        return text;
    }

    /// <summary>
    /// The candidate, which must not be null.
    /// </summary>
    public static Holder Found(Holder? candidate) {
        Holder? found = candidate;

        if (found == null) {
            throw new InvalidOperationException("none");
        }

        return found;
    }

    /// <summary>
    /// A list made by adding after creating it.
    /// </summary>
    public static List<int> Initialized() {
        List<int> values = new();
        values.Add(1);
        return values;
    }

    /// <summary>
    /// An array made with an array creation expression.
    /// </summary>
    public static int[] ArrayValues() => new int[] { 1, 2 };

    /// <summary>
    /// A tuple element read by its item name.
    /// </summary>
    public static int TupleItem((int Count, int Total) pair) => pair.Item1 + pair.Total;

    /// <summary>
    /// The length of the text, or null.
    /// </summary>
    public static int? NullPropagation(string? text) => text == null ? null : text.Length;

    /// <summary>
    /// A holder set after creating it.
    /// </summary>
    public static Holder ObjectInitializer() {
        Holder holder = new();
        holder.Value = 1;
        return holder;
    }

    /// <summary>
    /// The start plus the extra, without a compound assignment.
    /// </summary>
    public static int Compound(int start, int extra) {
        int total = start;
        total = total + extra;
        return total;
    }

    /// <summary>
    /// The flag through a conditional.
    /// </summary>
    public static bool Simplified(bool flag) => flag ? true : false;

    /// <summary>
    /// The value in a text, with ToString in the interpolation.
    /// </summary>
    public static string Interpolated(int value) => $"Value {value.ToString()}";

    /// <summary>
    /// One, with a parameter that nothing reads.
    /// </summary>
    public static int Unused(int ignored) => 1;

    /// <summary>
    /// A built-in type declared with var.
    /// </summary>
    public static int VarBuiltIn(int start) {
        var count = start + 1;
        return count * 2;
    }

    /// <summary>
    /// A cast declared with its type.
    /// </summary>
    public static int VarApparent(object source) {
        Holder cast = (Holder)source;
        return cast.Value;
    }

    /// <summary>
    /// One, with a block body.
    /// </summary>
    public static int BlockBody() {
        return 1;
    }

    /// <summary>
    /// The values plus one, with a block lambda.
    /// </summary>
    public static IEnumerable<int> BlockLambda(IEnumerable<int> values) => values.Select(item => { return item + 1; });

    /// <summary>
    /// One plus the extra, through a local function with a block body.
    /// </summary>
    public static int LocalBlock(int extra) {
        return AddExtra(1);

        int AddExtra(int value) {
            return value + extra;
        }
    }

    /// <summary>
    /// The value twice, through a local function that captures nothing.
    /// </summary>
    public static int StaticLocal(int value) {
        return Twice(value);

        int Twice(int number) => number * 2;
    }

    /// <summary>
    /// The length of the source as text, with as and a null check.
    /// </summary>
    public static int AsCheck(object source) {
        string? text = source as string;

        if (text != null) {
            return text.Length;
        }

        return 0;
    }

    /// <summary>
    /// The length of the source as text, with is and a cast.
    /// </summary>
    public static int IsCast(object source) {
        if (source is string) {
            return ((string)source).Length;
        }

        return 0;
    }

    /// <summary>
    /// Whether the inner value is one, with a nested property pattern.
    /// </summary>
    public static bool Extended(Holder holder) => holder is { Inner: { Value: 1 } };

    /// <summary>
    /// Whether the source is not text, with a negated is.
    /// </summary>
    public static bool NotPattern(object source) => !(source is string);

    /// <summary>
    /// Whether the value is one or two, with two comparisons.
    /// </summary>
    public static bool OrPattern(int value) => value == 1 || value == 2;

    /// <summary>
    /// Calls the callback after a null check.
    /// </summary>
    public static void Raise(Action? callback) {
        if (callback != null) {
            callback();
        }
    }

    /// <summary>
    /// Two, with its modifiers out of order.
    /// </summary>
    static public int Order() => 2;

    /// <summary>
    /// One when the flag is set, with an if without braces.
    /// </summary>
    public static int NoBraces(bool flag) {
        if (flag) return 1;

        return 0;
    }

    /// <summary>
    /// Whether a new source is cancelled, with a using block.
    /// </summary>
    public static bool UsingBlock() {
        using (var source = new CancellationTokenSource()) {
            return source.IsCancellationRequested;
        }
    }

    /// <summary>
    /// The counter, read under a lock on an object.
    /// </summary>
    public int Locked() {
        lock (_gate) {
            return _counter;
        }
    }

    /// <summary>
    /// The absolute values, with a lambda that only calls a method.
    /// </summary>
    public static IEnumerable<int> MethodGroup(IEnumerable<int> values) => values.Select(value => Math.Abs(value));

    /// <summary>
    /// Zero, with a default expression that names its type.
    /// </summary>
    public static int DefaultValue() => default(int);

    /// <summary>
    /// The sum of a pair kept in one variable.
    /// </summary>
    public static int Deconstruct() {
        var pair = (First: 1, Second: 2);
        return pair.First + pair.Second;
    }

    /// <summary>
    /// The number in the text, with the out variable declared before.
    /// </summary>
    public static int OutVariable(string text) {
        int parsed;
        bool ok = int.TryParse(text, out parsed);
        return ok ? parsed : 0;
    }

    /// <summary>
    /// The values plus one, with a typed lambda parameter.
    /// </summary>
    public static IEnumerable<int> TypedLambda(IEnumerable<int> values) => values.Select((int item) => item + 1);

    /// <summary>
    /// The last character of the text, without the index operator.
    /// </summary>
    public static char Last(string text) => text[text.Length - 1];

    /// <summary>
    /// The value twice, with a lambda in a local.
    /// </summary>
    public static int LambdaLocal(int value) {
        Func<int, int> twice = item => item * 2;
        return twice(value);
    }

    /// <summary>
    /// The text after its first character, with Substring.
    /// </summary>
    public static string Rest(string text) => text.Substring(1, text.Length - 1);

    /// <summary>
    /// The difference after a swap through a temporary.
    /// </summary>
    public static int Swap(int first, int second) {
        int temp = first;
        first = second;
        second = temp;
        return first - second;
    }

    /// <summary>
    /// The name of a list, with a type argument in nameof.
    /// </summary>
    public static string Unbound() => nameof(List<int>);

    /// <summary>
    /// Twice the start, after a value that nothing reads.
    /// </summary>
    public static int Overwritten(int start) {
        int value = start + 1;
        value = start * 2;
        return value;
    }

    /// <summary>
    /// Twice the start, through a local in Pascal case.
    /// </summary>
    public static int PascalLocal(int start) {
        int Total = start + 1;
        return Total * 2;
    }

    /// <summary>
    /// The sum, with the operator at the end of the first line.
    /// </summary>
    public static int Wrapped(int first, int second) => first +
        second;
}

/// <summary>
/// A value and an inner holder.
/// </summary>
public sealed class Holder {
    /// <summary>
    /// The value.
    /// </summary>
    public int Value { get; set; }

    /// <summary>
    /// The inner holder.
    /// </summary>
    public Holder? Inner { get; set; }

    /// <summary>
    /// The sum of the values, with a block body.
    /// </summary>
    public static Holder operator +(Holder left, Holder right) {
        return new() { Value = left.Value + right.Value };
    }

    /// <summary>
    /// The value, with a block body.
    /// </summary>
    public static implicit operator int(Holder holder) {
        return holder.Value;
    }
}

/// <summary>
/// A constructor with a block body.
/// </summary>
public sealed class ConstructorTrial {
    /// <summary>
    /// Writes a line.
    /// </summary>
    public ConstructorTrial() {
        Console.WriteLine("made");
    }
}

/// <summary>
/// A constructor that only stores its parameter.
/// </summary>
public sealed class PrimaryTrial {
    /// <summary>
    /// The value.
    /// </summary>
    private readonly int _value;

    /// <summary>
    /// Stores the value.
    /// </summary>
    public PrimaryTrial(int value) => _value = value;

    /// <summary>
    /// Twice the value.
    /// </summary>
    public int Doubled() => _value * 2;
}

/// <summary>
/// A null check and a throw before an assignment.
/// </summary>
public sealed class ThrowTrial {
    /// <summary>
    /// The text.
    /// </summary>
    private readonly string _text;

    /// <summary>
    /// Stores the text, which must not be null.
    /// </summary>
    public ThrowTrial(string? text) {
        if (text == null) {
            throw new ArgumentNullException(nameof(text));
        }

        _text = text;
    }

    /// <summary>
    /// The length of the text.
    /// </summary>
    public int Length() => _text.Length;
}

/// <summary>
/// A hash code combined by hand.
/// </summary>
public sealed class HashTrial {
    /// <summary>
    /// The first part.
    /// </summary>
    private readonly int _first = 1;

    /// <summary>
    /// The second part.
    /// </summary>
    private readonly int _second = 2;

    /// <summary>
    /// The hash code of both parts.
    /// </summary>
    public override int GetHashCode() {
        int hashCode = -1923861349;
        hashCode = (hashCode * -1521134295) + _first.GetHashCode();
        hashCode = (hashCode * -1521134295) + _second.GetHashCode();
        return hashCode;
    }
}

/// <summary>
/// A struct whose members are all read-only.
/// </summary>
public struct ReadonlyCandidate {
    /// <summary>
    /// The left value.
    /// </summary>
    public int Left { get; }
}

/// <summary>
/// A struct with a member that changes nothing.
/// </summary>
public struct MemberCandidate {
    /// <summary>
    /// The count.
    /// </summary>
    private int _count;

    /// <summary>
    /// Sets the count to zero.
    /// </summary>
    public void Reset() => _count = 0;

    /// <summary>
    /// The count.
    /// </summary>
    public int Read() => _count;
}

/// <summary>
/// An interface whose name lacks the leading I.
/// </summary>
public interface Shape {
    /// <summary>
    /// The number of corners.
    /// </summary>
    int Corners();
}