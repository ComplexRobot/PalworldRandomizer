using PalworldRandomizer.Core.Serializer;

namespace PalworldRandomizer.Presentation.Storage;

/// <summary>
/// The app data folder, where the desktop app keeps its settings, its error log and the files of its web view.
/// </summary>
public static class AppDataFolder {
    /// <summary>
    /// The path of <paramref name="name"/> in the folder.
    /// </summary>
    public static string PathOf(string name) => UAssetData.AppDataPath(name);
}