using PalworldRandomizer.Core.PalworldDefinitions;

namespace PalworldRandomizer.Core.Serializer;

/// <summary>
/// Reads the words that the page shows from the game files. A table or a row that is missing or cannot be read costs
/// only its own words, for which the English ones stand in, and leaves a note in <paramref name="faults"/>. When the
/// system stops giving the archive, <see cref="VfsFileProvider.ReadFailure"/> still ends the loading.
/// </summary>
/// <param name="files">The game files.</param>
/// <param name="elementTypes">The names of the element types of the game.</param>
/// <param name="workKinds">The names of the kinds of work suitability of the game.</param>
/// <param name="faults">Takes what the game files lack.</param>
internal sealed class GameWordReader(VfsFileProvider files, IReadOnlyList<string> elementTypes,
    IReadOnlyList<string> workKinds, ListFaults faults) {
    /// <summary>The rows with the words in <see cref="AssetPaths.WordTable"/>.</summary>
    private readonly string[] _wordRows = [
        WordRows.Alpha, WordRows.HumanBoss, WordRows.TowerBoss, WordRows.Element, WordRows.WorkSuitability,
        WordRows.Level, WordRows.PalpediaNumber,
        .. elementTypes.Select(WordRows.ElementRow), .. workKinds.Select(WordRows.WorkRow),
    ];

    /// <summary>
    /// The rows for element types and kinds of work suitability that are new to the app, which the game need not have.
    /// </summary>
    private readonly HashSet<string> _newRows = [
        .. elementTypes.Except(KnownElementTypes.All).Select(WordRows.ElementRow),
        .. workKinds.Except(KnownWorkKinds.All).Select(WordRows.WorkRow),
    ];

    /// <summary>The codes of the languages of the game that lack a row, by the name of the row.</summary>
    private readonly SortedDictionary<string, List<string>> _gaps = [with(StringComparer.Ordinal)];

    /// <summary>
    /// Returns the words in every language of the app, by the code of the language. A language that the game lacks,
    /// such as Dutch, has the English ones.
    /// </summary>
    public IReadOnlyDictionary<string, GameWords> Read() {
        Dictionary<string, string> english = ReadLanguage(GameLanguages.English);
        var words = GameLanguages.ReadCodes().ToDictionary(language => language, language => WordsIn(
            language == GameLanguages.English ? english : ReadLanguage(language), english));

        foreach ((string row, List<string> languages) in _gaps) {
            faults.Add($"The row '{row}' is missing in: {string.Join(", ", languages)}.");
        }

        return words.AsReadOnly();
    }

    /// <summary>
    /// The words of a language with these <paramref name="texts"/> by the names of the rows, and with those of
    /// <paramref name="english"/> for the rows that it lacks.
    /// </summary>
    private GameWords WordsIn(Dictionary<string, string> texts, Dictionary<string, string> english) {
        return new(Word(WordRows.Alpha), Word(WordRows.Predator), Word(WordRows.HumanBoss), Word(WordRows.TowerBoss),
            Word(WordRows.Element), Word(WordRows.WorkSuitability), Word(WordRows.Level),
            Word(WordRows.PalpediaNumber),
            [.. elementTypes.Select(name => Word(WordRows.ElementRow(name)))],
            [.. workKinds.Select(name => Word(WordRows.WorkRow(name)))]);

        string? Word(string row) => texts.GetValueOrDefault(row) ?? english.GetValueOrDefault(row);
    }

    /// <summary>
    /// Returns the usable words in the <paramref name="language"/> by the names of their rows, or none when the
    /// game lacks the language.
    /// </summary>
    private Dictionary<string, string> ReadLanguage(string language) {
        Dictionary<string, string> words = [];
        AddRows(words, language, AssetPaths.WordTable, _wordRows);
        AddRows(words, language, AssetPaths.NamePrefixTextTable, [WordRows.Predator]);
        return words;
    }

    /// <summary>
    /// Adds the usable texts of the <paramref name="rows"/> of a <paramref name="table"/> in the
    /// <paramref name="language"/> to <paramref name="words"/>. A row without one is no fault when the game has it, as
    /// with a placeholder.
    /// </summary>
    private void AddRows(Dictionary<string, string> words, string language, string table, string[] rows) {
        string path = GameLanguages.PathIn(language, table);

        // A language with names is one of the game, so its other tables have to be there too.
        if (!files.Files.ContainsKey(path)
            && !files.Files.ContainsKey(GameLanguages.PathIn(language, AssetPaths.PalNameTextTable))) {
            return;
        }

        Dictionary<string, string?> texts = [];

        if (ContentCheck.FailureOf(() => texts = TextRowReader.Read(files, path, rows)) is Exception failure) {
            faults.Add($"The table '{path}' cannot be read. {failure.Message}");
            return;
        }

        foreach (string row in rows) {
            if (!texts.TryGetValue(row, out string? text)) {
                NoteGap(row, language);
            } else if (NameTexts.Usable(text) is string word) {
                words.Add(row, word);
            }
        }
    }

    /// <summary>
    /// Notes that the game lacks the <paramref name="row"/> in the <paramref name="language"/>, unless the row is one
    /// for something new.
    /// </summary>
    private void NoteGap(string row, string language) {
        if (_newRows.Contains(row)) {
            return;
        }

        if (!_gaps.TryGetValue(row, out List<string>? languages)) {
            languages = [];
            _gaps.Add(row, languages);
        }

        languages.Add(language);
    }
}