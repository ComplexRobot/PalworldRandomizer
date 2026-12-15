using System.IO;

namespace PalworldRandomizer.Core.Settings;

/// <summary>
/// Keeps each settings file as a file in one folder, which it creates when it is missing.
/// </summary>
public sealed class FileSettingsStorage : ISettingsStorage {
    /// <summary>
    /// The ending of the file a write goes to before it replaces the settings file.
    /// </summary>
    private const string TemporaryEnding = ".tmp";

    /// <summary>
    /// The folder that holds the files.
    /// </summary>
    private readonly string folder;

    /// <summary>
    /// Creates <paramref name="folder"/> when it is missing.
    /// </summary>
    public FileSettingsStorage(string folder) {
        this.folder = folder;
        Directory.CreateDirectory(folder);
    }

    /// <inheritdoc/>
    public string? Read(string name) {
        string path = Path.Combine(folder, name);
        return File.Exists(path) ? File.ReadAllText(path) : null;
    }

    /// <inheritdoc/>
    public void Write(string name, string text) {
        string path = Path.Combine(folder, name);
        File.WriteAllText(path + TemporaryEnding, text);
        File.Move(path + TemporaryEnding, path, true);
    }
}