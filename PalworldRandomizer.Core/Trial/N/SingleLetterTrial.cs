using L = System.Collections.Generic.List<int>;

namespace PalworldRandomizer.Core.Trial.N;

/// <summary>
/// Declares a name of one letter of each kind that the single-letter names check judges, and a name of each kind that
/// it exempts.
/// </summary>
public sealed class SingleLetterTrial {
    /// <summary>
    /// The factor of the trial.
    /// </summary>
    public const int C = 3;

    /// <summary>
    /// Raised by <see cref="Raise"/>.
    /// </summary>
    public event Action? E;

    /// <summary>
    /// Takes a number and returns a number.
    /// </summary>
    public delegate int D(int value);

    /// <summary>
    /// The choices of the trial.
    /// </summary>
    public enum Choice {
        /// <summary>
        /// The only choice.
        /// </summary>
        A,
    }

    /// <summary>
    /// A class with no members.
    /// </summary>
    public sealed class K { }

    /// <summary>
    /// The factor of the trial.
    /// </summary>
    public int P => C;

    /// <summary>
    /// Raises <see cref="E"/>.
    /// </summary>
    public void Raise() => E?.Invoke();

    /// <summary>
    /// The number plus the factor of the trial.
    /// </summary>
    public static int M(int n) => n + C;

    /// <summary>
    /// The item it is given.
    /// </summary>
    public static T Echo<T>(T item) => item;

    /// <summary>
    /// Adds the parsed text, the numbers of the list, the quotient and remainder by <see cref="C"/> and the counters
    /// of a loop, multiplies the sum by <see cref="C"/>, and adds one to a result that is not negative.
    /// </summary>
    public static int Statements(L items, string text) {
        int v = int.TryParse(text, out int o) ? o : 0;

        foreach (int f in items) {
            v += f;
        }

        (int q, int remainder) = Math.DivRem(v, C);
        v += q + remainder;

        for (int i = 0; i < C; i++) {
            v += F(i);
        }

        try {
            v = checked(v * C);
        } catch (OverflowException x) {
            v = x.HResult;
        }

        if (v < 0) {
            goto G;
        }

        v++;
    G:
        return v;

        static int F(int value) => value * C;
    }

    /// <summary>
    /// Pairs the sum of the doubled and the scaled numbers of the list with the number in the boxed value.
    /// </summary>
    public static (int H, int Count) Expressions(L items, object boxed) {
        int doubled = items.Select(static delegate (int z) { return z * 2; }).Sum();
        int scaled = items.Select(static y => y * C).Aggregate(0, static (s, w) => s + w);
        var record = new { Z = boxed is int p ? p : 0 };
        var pair = (J: doubled + scaled, Count: record.Z);
        return pair;
    }

    /// <summary>
    /// Counts for each number of the list the numbers equal to it times <see cref="C"/>, and adds <see cref="C"/> for
    /// each number of the list.
    /// </summary>
    public static int Query(L items) {
        IEnumerable<int> joined = from a in items
                                  let b = a * C
                                  join c in items on b equals c into g
                                  select g.Count() into r
                                  select r;
        IEnumerable<int> each = from _ in items
                                select C;
        return joined.Sum() + each.Sum();
    }
}