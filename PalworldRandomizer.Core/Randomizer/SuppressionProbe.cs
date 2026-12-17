using System.Diagnostics.CodeAnalysis;

namespace PalworldRandomizer.Core.Randomizer;

/// <summary>
/// Trial fixture for #161 that holds source suppressions with and without a diagnostic to suppress.
/// </summary>
internal sealed class SuppressionProbe {
    /// <summary>
    /// The first number the sum adds, named against the field naming rule.
    /// </summary>
    [SuppressMessage("Style", "IDE1006:Naming Styles", Justification = "Needed trial suppression.")]
    private readonly int first = 1;

    /// <summary>
    /// The second number the sum adds, named by the field naming rule.
    /// </summary>
    [SuppressMessage("Style", "IDE1006:Naming Styles", Justification = "Unneeded trial suppression.")]
    private readonly int _second = 2;

    /// <summary>
    /// Returns the sum of both numbers.
    /// </summary>
    /// <returns>The sum of both numbers.</returns>
    public int Total() {
#pragma warning disable IDE1006 // Needed trial suppression.
        int Sum = first + _second;
#pragma warning restore IDE1006
#pragma warning disable CS0219, IDE1006 // Unneeded trial suppression.
        int total = Sum;
#pragma warning restore CS0219, IDE1006
        return total;
    }
}