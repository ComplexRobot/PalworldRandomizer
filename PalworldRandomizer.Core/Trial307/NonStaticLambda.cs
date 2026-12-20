namespace PalworldRandomizer.Core.Trial307;

/// <summary>
/// Plants IDE0320 (.editorconfig L147): a lambda that captures nothing and is not static.
/// </summary>
public static class NonStaticLambda {
    /// <summary>
    /// Returns a function that doubles its argument.
    /// </summary>
    /// <returns>The doubling function.</returns>
    public static Func<int, int> Doubler() => value => value * 2;
}