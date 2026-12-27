namespace PalworldRandomizer.Core.Serializer;

/// <summary>
/// Keeps the files that the app generates, each under a name that <see cref="FileNameDate"/> makes from the current
/// time. When an older file has the name, the new file gets a number behind the date.
/// </summary>
public interface IGeneratedFileStore {
    /// <summary>
    /// Saves the areas and the options of a generation in two files that share their name.
    /// </summary>
    /// <param name="dateFormat">The format of the date in the name.</param>
    /// <param name="csv">The areas as CSV.</param>
    /// <param name="json">The options as JSON.</param>
    void SaveGeneration(string dateFormat, string csv, string json);

    /// <summary>
    /// Saves a backup of the areas.
    /// </summary>
    /// <param name="dateFormat">The format of the date in the name.</param>
    /// <param name="csv">The areas as CSV.</param>
    void SaveBackup(string dateFormat, string csv);

    /// <summary>
    /// The lines of the most recently written CSV file of all generations and backups, or null when the store holds
    /// none.
    /// </summary>
    string[]? ReadNewestCsv();
}