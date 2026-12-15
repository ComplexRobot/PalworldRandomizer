namespace PalworldRandomizer.Presentation.Storage;

/// <summary>
/// The place the settings files are kept, which a UI hands in: a folder on desktop, the browser's storage in the
/// browser.
/// </summary>
public interface ISettingsStorage {
    /// <summary>
    /// The name of the folder that holds the settings files, below the app data folder.
    /// </summary>
    const string FolderName = PalworldRandomizer.Core.Settings.ISettingsStorage.FolderName;

    /// <summary>
    /// The text of the settings file <paramref name="name"/>, or null when it was never written.
    /// </summary>
    string? Read(string name);

    /// <summary>
    /// Replaces the text of the settings file <paramref name="name"/>.
    /// </summary>
    void Write(string name, string text);
}