using System.Runtime.InteropServices.JavaScript;
using PalworldRandomizer.Presentation.Storage;

namespace PalworldRandomizer.Browser;

/// <summary>
/// Keeps the error log as one entry of the browser's <c>localStorage</c>. The log leaves room for the settings of the
/// page, which lie there too, and drops its oldest text once it is full.
/// </summary>
internal sealed partial class LocalStorage : IErrorLog {
    /// <summary>
    /// The key of the error log, the path the file has on desktop.
    /// </summary>
    private const string _errorLogKey = "Palworld-Randomizer/error-log.txt";

    /// <summary>
    /// The most characters that the log holds.
    /// </summary>
    private const int _maximumLogLength = 100_000;

    /// <summary>
    /// Appends <paramref name="entry"/> to the log. Writes it to standard error, which is the console of the browser,
    /// when the browser refuses the access to its storage.
    /// </summary>
    public void Append(string entry) {
        try {
            string log = GetItem(_errorLogKey) + entry;
            SetItem(_errorLogKey, log[Math.Max(0, log.Length - _maximumLogLength)..]);
        } catch (JSException refusal) {
            Console.Error.WriteLine($"{refusal.Message}\n{entry}");
        }
    }

    /// <summary>
    /// The value that <c>localStorage</c> holds under <paramref name="key"/>, or null.
    /// </summary>
    [JSImport("globalThis.localStorage.getItem")]
    private static partial string? GetItem(string key);

    /// <summary>
    /// Stores <paramref name="value"/> in <c>localStorage</c> under <paramref name="key"/>.
    /// </summary>
    [JSImport("globalThis.localStorage.setItem")]
    private static partial void SetItem(string key, string value);
}