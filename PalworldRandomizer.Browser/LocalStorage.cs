using System.Runtime.InteropServices.JavaScript;
using PalworldRandomizer.Presentation.Storage;

namespace PalworldRandomizer.Browser;

/// <summary>
/// Keeps each settings file and the error log as one entry each of the browser's <c>localStorage</c>.
/// </summary>
internal sealed partial class LocalStorage : ISettingsStorage, IErrorLog {
    /// <summary>
    /// The start of the key of each settings entry, the path the file has on desktop.
    /// </summary>
    private const string _prefix = "Palworld-Randomizer/" + ISettingsStorage.FolderName + "/";

    /// <summary>
    /// The key of the error log, the path the file has on desktop.
    /// </summary>
    private const string _errorLogKey = "Palworld-Randomizer/error-log.txt";

    /// <inheritdoc/>
    public string? Read(string name) => GetItem(_prefix + name);

    /// <inheritdoc/>
    public void Write(string name, string text) => SetItem(_prefix + name, text);

    /// <inheritdoc/>
    public void Append(string entry) => SetItem(_errorLogKey, GetItem(_errorLogKey) + entry);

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