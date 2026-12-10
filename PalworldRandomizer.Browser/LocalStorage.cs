using System.Runtime.InteropServices.JavaScript;
using PalworldRandomizer.Serializer;
using PalworldRandomizer.Settings;

namespace PalworldRandomizer.Browser;

/// <summary>
/// Keeps each settings file and the error log as one entry each of the browser's <c>localStorage</c>.
/// </summary>
internal sealed partial class LocalStorage : ISettingsStorage {
    /// <summary>
    /// The start of the key of each settings entry, the path the file has on desktop.
    /// </summary>
    private const string Prefix = "Palworld-Randomizer/" + ISettingsStorage.FolderName + "/";

    /// <summary>
    /// The key of the error log, the path the file has on desktop.
    /// </summary>
    private const string ErrorLogKey = "Palworld-Randomizer/error-log.txt";

    /// <summary>
    /// The format of the time of an error log entry: UTC, ending in Z.
    /// </summary>
    private const string UtcTimeFormat = "u";

    /// <inheritdoc/>
    public string? Read(string name) => GetItem(Prefix + name);

    /// <inheritdoc/>
    public void Write(string name, string text) => SetItem(Prefix + name, text);

    /// <summary>
    /// Appends an entry with the current time in UTC, which ends in Z, and <paramref name="exception"/> to the error
    /// log.
    /// </summary>
    public void LogException(Exception exception) =>
        SetItem(ErrorLogKey,
            GetItem(ErrorLogKey) + UAssetData.ErrorLogEntry(DateTime.UtcNow.ToString(UtcTimeFormat), exception));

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