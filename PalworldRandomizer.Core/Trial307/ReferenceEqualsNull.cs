namespace PalworldRandomizer.Core.Trial307;

/// <summary>
/// Plants IDE0041 (.editorconfig L101): a null check through ReferenceEquals.
/// </summary>
public static class ReferenceEqualsNull {
    /// <summary>
    /// Returns whether the item is null.
    /// </summary>
    /// <param name="item">The item to check.</param>
    /// <returns>True when the item is null.</returns>
    public static bool IsMissing(object? item) => ReferenceEquals(item, null);
}