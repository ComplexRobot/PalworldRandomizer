namespace PalworldRandomizer.Core.Trial307;

/// <summary>
/// Plants IDE2003 (.editorconfig L116): a return statement right after the if block.
/// </summary>
public static class StatementAfterBlock {
    /// <summary>
    /// Returns the value, or zero when the value is negative.
    /// </summary>
    /// <param name="value">The value to clamp.</param>
    /// <returns>The clamped value.</returns>
    public static int Clamp(int value) {
        if (value < 0) {
            value = 0;
        }
        return value;
    }
}