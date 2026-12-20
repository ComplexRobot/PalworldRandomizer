namespace PalworldRandomizer.Core.FormatterTrial;

/// <summary>Holds the IDE0049, IDE0003, IDE0079 and operator placement plants of the formatter trial.</summary>
/// <param name="value">The value the plants read.</param>
internal sealed class StylePlants(int value) {
    /// <summary>The value the plants read.</summary>
    private readonly int _value = value;

    /// <summary>Returns the value plus one.</summary>
    internal int Next() {
        Int32 next = _value + 1;
        return next;
    }

    /// <summary>Returns an empty text.</summary>
    internal static string Empty() => String.Empty;

    /// <summary>Returns the value doubled.</summary>
    internal int Doubled() => this._value * 2;

#pragma warning disable CA1822
    /// <summary>Returns the value tripled.</summary>
    internal int Tripled() => _value * 3;
#pragma warning restore CA1822

#pragma warning disable CA1051
    /// <summary>Returns the value quadrupled.</summary>
    internal int Quadrupled() => _value * 4;
#pragma warning restore CA1051

    /// <summary>Tells whether the value is positive and even.</summary>
    internal bool IsPositiveEven() => _value > 0 &&
        _value % 2 == 0;
}