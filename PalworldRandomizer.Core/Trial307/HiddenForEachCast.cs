namespace PalworldRandomizer.Core.Trial307;

/// <summary>
/// Plants IDE0220 (.editorconfig L98): a foreach loop that casts each item without a cast in source.
/// </summary>
public static class HiddenForEachCast {
    /// <summary>
    /// Writes each item to the console as a string.
    /// </summary>
    /// <param name="items">The items to write.</param>
    public static void WriteAll(IEnumerable<object> items) {
        foreach (string item in items) {
            Console.WriteLine(item);
        }
    }
}