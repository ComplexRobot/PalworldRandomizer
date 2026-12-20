namespace PalworldRandomizer.Core.ReviewTrial;

/// <summary>
/// Review trial of #307: IDE0016 in constructors and IDE0070 in the shape of the earlier trial. Never lands.
/// </summary>
public sealed class ConstructorThrowTrial {
    /// <summary>
    /// The stored text.
    /// </summary>
    private readonly string _text;

    /// <summary>
    /// IDE0016 in a constructor whose parameter may be null, as the earlier trial wrote it.
    /// </summary>
    public ConstructorThrowTrial(string? text) {
        if (text == null) {
            throw new ArgumentNullException(nameof(text));
        }

        _text = text;
    }

    /// <summary>
    /// IDE0016 in a constructor whose parameter is not nullable.
    /// </summary>
    public ConstructorThrowTrial(string text, int count) {
        if (text == null) {
            throw new ArgumentNullException(nameof(text));
        }

        _text = text;
    }

    /// <summary>
    /// The length of the stored text.
    /// </summary>
    public int Length() => _text.Length;

    /// <summary>
    /// Anonymous types, object initializers and queries on one line in return statements.
    /// </summary>
    public static object Returns(int selector, int[] values) {
        if (selector == 1) {
            return new { A = 3, B = 4 };
        }

        if (selector == 2) {
            return new FormatGapTrial.Pair() { A = 3, B = 4 };
        }

        return from a in values from b in values select a * b;
    }

    /// <summary>
    /// IDE0070 in the shape of the earlier trial: two int fields, an int accumulator and parentheses.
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
}