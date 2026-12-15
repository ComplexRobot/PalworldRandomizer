namespace PalworldRandomizer.Presentation.Storage;

/// <summary>
/// The settings storage that a UI hands in, handed on to the core.
/// </summary>
/// <param name="storage">The settings storage that the UI handed in.</param>
internal sealed class CoreSettingsStorage(ISettingsStorage storage)
    : PalworldRandomizer.Core.Settings.ISettingsStorage {
    /// <inheritdoc/>
    public string? Read(string name) => storage.Read(name);

    /// <inheritdoc/>
    public void Write(string name, string text) => storage.Write(name, text);
}