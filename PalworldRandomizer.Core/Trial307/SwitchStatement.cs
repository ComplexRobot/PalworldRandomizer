namespace PalworldRandomizer.Core.Trial307;

/// <summary>
/// Plants IDE0066 (.editorconfig L141): a switch statement that a switch expression can replace.
/// </summary>
public static class SwitchStatement {
    /// <summary>
    /// Returns the English name of 1, or "other" for any other number.
    /// </summary>
    /// <param name="number">The number to name.</param>
    /// <returns>The name of the number.</returns>
    public static string Name(int number) {
        switch (number) {
            case 1:
                return "one";
            default:
                return "other";
        }
    }
}