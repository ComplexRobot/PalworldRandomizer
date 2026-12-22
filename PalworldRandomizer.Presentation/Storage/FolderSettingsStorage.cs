using PalworldRandomizer.Core.Serializer;

namespace PalworldRandomizer.Presentation.Storage;

/// <summary>
/// Keeps each settings file as a file in one folder, which it creates when it is missing.
/// </summary>
/// <param name="folder">The folder that holds the settings files.</param>
public sealed class FolderSettingsStorage(string folder) : ISettingsStorage {
    /// <summary>
    /// The core's storage of the files in the folder.
    /// </summary>
    private readonly PalworldRandomizer.Core.Settings.FileSettingsStorage _files = new(folder);

    /// <summary>
    /// The storage in the folder <see cref="ISettingsStorage.FolderName"/> of the app data folder, where the desktop
    /// app keeps its settings.
    /// </summary>
    /// <returns>The storage, whose folder exists.</returns>
    public static FolderSettingsStorage InAppData() => new(AppDataFolder(ISettingsStorage.FolderName));

    /// <summary>
    /// The path of the folder <paramref name="name"/> in the app data folder, where a host may keep files of its own
    /// beside the settings.
    /// </summary>
    public static string AppDataFolder(string name) => UAssetData.AppDataPath(name);

    /// <inheritdoc/>
    public string? Read(string name) => _files.Read(name);

    /// <inheritdoc/>
    public void Write(string name, string text) => _files.Write(name, text);
}