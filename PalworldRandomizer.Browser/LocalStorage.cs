using System.Runtime.InteropServices.JavaScript;
using PalworldRandomizer.Settings;

namespace PalworldRandomizer.Browser;

/// <summary>
/// Keeps each settings file and the error log as one entry each of the browser's <c>localStorage</c>.
/// </summary>
internal sealed partial class LocalStorage : ISettingsStorage {
    /// <summary>
    /// The start of the key of each settings entry, the path the file has on desktop.
    /// </summary>
    private const string Prefix = "Palworld-Randomizer/Config/";

    /// <summary>
    /// The key of the error log, the path the file has on desktop.
    /// </summary>
    private const string ErrorLogKey = "Palworld-Randomizer/error-log.txt";

    /// <inheritdoc/>
    public string? Read(string name) => GetItem(Prefix + name);

    /// <inheritdoc/>
    public void Write(string name, string text) => SetItem(Prefix + name, text);

    /// <summary>
    /// Appends the current time and <paramref name="exception"/> to the error log, in the form the desktop app
    /// writes to <c>error-log.txt</c>.
    /// </summary>
    public void LogException(Exception exception) =>
        SetItem(ErrorLogKey, $"{GetItem(ErrorLogKey)}{DateTime.Now}\n{exception}\n\n\n");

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