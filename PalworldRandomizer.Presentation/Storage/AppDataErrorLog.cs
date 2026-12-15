using PalworldRandomizer.Core.Serializer;

namespace PalworldRandomizer.Presentation.Storage;

/// <summary>
/// The error log of the desktop app: the file error-log.txt in the app data folder.
/// </summary>
public sealed class AppDataErrorLog : IErrorLog {
    /// <inheritdoc/>
    public void Append(string entry) => UAssetData.AppendToErrorLog(entry);
}