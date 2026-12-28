using PalworldRandomizer.Core.PalworldDefinitions;

namespace PalworldRandomizer.Core.Serializer;

/// <summary>
/// Reads the tables with the names of the characters from the game files.
/// </summary>
internal static class NameTextReader {
    /// <summary>
    /// Returns the texts of the name tables in every language of the app, by the code of the language. The texts of a
    /// table that <paramref name="files"/> lack in a language, or whose content cannot be read to its end, are the
    /// English ones. Throws like <see cref="VfsFileProvider.LoadDataTableText"/> when an English table cannot be read.
    /// </summary>
    public static IReadOnlyDictionary<string, NameTexts> Read(VfsFileProvider files) {
        Dictionary<string, string?> englishPals = ReadEnglish(files, AssetPaths.PalNameTextTable);
        Dictionary<string, string?> englishHumans = ReadEnglish(files, AssetPaths.HumanNameTextTable);
        return GameLanguages.ReadCodes()
            .ToDictionary(language => language, language => new NameTexts(
                ReadTable(files, language, AssetPaths.PalNameTextTable, englishPals),
                ReadTable(files, language, AssetPaths.HumanNameTextTable, englishHumans)))
            .AsReadOnly();
    }

    /// <summary>
    /// Returns the English texts of the <paramref name="table"/>.
    /// </summary>
    private static Dictionary<string, string?> ReadEnglish(VfsFileProvider files, string table) =>
        files.LoadDataTableText(GameLanguages.PathIn(GameLanguages.English, table));

    /// <summary>
    /// Returns the texts of the <paramref name="table"/> in the <paramref name="language"/>, or
    /// <paramref name="english"/> for English and where the files have no such table that can be read. When the system
    /// stops giving the archive, <see cref="VfsFileProvider.ReadFailure"/> still ends the loading.
    /// </summary>
    private static Dictionary<string, string?> ReadTable(VfsFileProvider files, string language, string table,
        Dictionary<string, string?> english) {
        string path = GameLanguages.PathIn(language, table);

        if (language == GameLanguages.English || !files.Files.ContainsKey(path)) {
            return english;
        }

        Dictionary<string, string?> texts = [];
        return ContentCheck.FailureOf(() => texts = files.LoadDataTableText(path)) is null ? texts : english;
    }
}