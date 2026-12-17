using NUnit.Framework;
using PalworldRandomizer.Core.Localization;
using PalworldRandomizer.Core.Settings;
using PalworldRandomizer.Presentation.Localization;
using PalworldRandomizer.Presentation.ViewModels;

namespace ShellTests;

/// <summary>
/// Plain tests of the language selector's view model and its language rows on the real language list.
/// </summary>
public sealed class LanguageSelectorViewModelTests {
    /// <summary>
    /// The code of French in the language list.
    /// </summary>
    private const string _french = "fr";

    /// <summary>
    /// The code of German in the language list, the made-up second language of the texts.
    /// </summary>
    private const string _german = "de";

    /// <summary>
    /// A language code that the language list does not hold.
    /// </summary>
    private const string _unknownCode = "xx";

    /// <summary>
    /// English texts for the tests.
    /// </summary>
    private const string _englishTexts = "Greeting: Hello\n";

    /// <summary>
    /// German texts for the tests.
    /// </summary>
    private const string _germanTexts = "Greeting: Hallo\n";

    /// <summary>
    /// A view model on the real language list that follows <paramref name="settings"/>.
    /// </summary>
    private static LanguageSelectorViewModel Selector(SetupSettings settings) => new(settings, new LanguageList());

    /// <summary>
    /// The language rows of the real language list that follow <paramref name="settings"/>.
    /// </summary>
    private static LanguageRows Rows(SetupSettings settings) => new(settings, new LanguageList());

    /// <summary>
    /// The row of the language of <paramref name="code"/> among <paramref name="rows"/>.
    /// </summary>
    private static LanguageRow RowOf(IEnumerable<LanguageRow> rows, string code) =>
        rows.Single(row => row.Choice.Code == code);

    /// <summary>
    /// The codes of the languages whose rows of <paramref name="rows"/> show the check mark.
    /// </summary>
    private static IEnumerable<string> CheckedCodes(IEnumerable<LanguageRow> rows) =>
        rows.Where(row => row.IsCurrent).Select(row => row.Choice.Code);

    /// <summary>
    /// Runs the command that chooses the language of <paramref name="code"/>.
    /// </summary>
    private static void Choose(LanguageSelectorViewModel selector, string code) =>
        selector.ChooseCommand.Execute(RowOf(selector.Rows, code).Choice);

    /// <summary>
    /// A settings store on <paramref name="folder"/>.
    /// </summary>
    private static SettingsStore Store(string folder) => new(new FileSettingsStorage(folder));

    /// <summary>
    /// The rows are the languages of the list, in its order, each with the name and the country code of its language.
    /// </summary>
    [Test]
    public void RowsAreTheListedLanguagesInOrder() {
        IReadOnlyList<LanguageChoice> listed = new LanguageList().Read();
        IReadOnlyList<LanguageRow> rows = Selector(new()).Rows;
        Assert.That(rows.Select(row => row.Choice.Code), Is.EqualTo(listed.Select(choice => choice.Code)));
        Assert.That(rows.Select(row => row.Name), Is.EqualTo(listed.Select(choice => choice.Name)));
        Assert.That(rows.Select(row => row.CountryCode), Is.EqualTo(listed.Select(choice => choice.CountryCode)));
    }

    /// <summary>
    /// A choice writes its code into the Setup settings, and a second settings store reads it back from the file.
    /// </summary>
    [Test]
    public void ChoiceWritesItsCodeIntoTheSavedSettings() {
        string folder = Path.Combine(Path.GetTempPath(), Path.GetRandomFileName());

        try {
            SetupSettings settings = Store(folder).Load<SetupSettings>(SetupSettings.FileName);
            Choose(Selector(settings), _german);
            Assert.That(settings.Language, Is.EqualTo(_german));
            Assert.That(Store(folder).Load<SetupSettings>(SetupSettings.FileName).Language, Is.EqualTo(_german));
        } finally {
            Directory.Delete(folder, true);
        }
    }

    /// <summary>
    /// A choice changes the texts to the chosen language.
    /// </summary>
    [Test]
    public void ChoiceChangesTheTexts() {
        SetupSettings settings = new();
        Texts texts = new(settings,
            new Dictionary<string, string> { [SetupSettings.English] = _englishTexts, [_german] = _germanTexts });
        Assert.That(texts["Greeting"], Is.EqualTo("Hello"));
        Choose(Selector(settings), _german);
        Assert.That(texts["Greeting"], Is.EqualTo("Hallo"));
    }

    /// <summary>
    /// The current choice is the one of the saved code, follows a change of it and reports the change.
    /// </summary>
    [Test]
    public void CurrentChoiceFollowsTheSavedCode() {
        SetupSettings settings = new() { Language = _french };
        LanguageSelectorViewModel selector = Selector(settings);
        List<string?> changes = [];
        selector.PropertyChanged += (_, change) => changes.Add(change.PropertyName);
        Assert.That(selector.CurrentChoice.Code, Is.EqualTo(_french));
        settings.Language = _german;
        Assert.That(selector.CurrentChoice.Code, Is.EqualTo(_german));
        Assert.That(changes, Is.EqualTo((List<string?>)[nameof(ILanguageSelectorViewModel.CurrentChoice)]));
    }

    /// <summary>
    /// A saved code that the list does not hold shows English as the current choice.
    /// </summary>
    [Test]
    public void UnknownSavedCodeShowsEnglish() =>
        Assert.That(Selector(new() { Language = _unknownCode }).CurrentChoice.Code, Is.EqualTo(SetupSettings.English));

    /// <summary>
    /// Only the row of the saved code has the check mark. It moves with a change of the code, and the two rows it
    /// leaves and reaches each report the change of <see cref="ILanguageRow.IsCurrent"/>.
    /// </summary>
    [Test]
    public void CheckMarkFollowsTheSavedCode() {
        SetupSettings settings = new() { Language = _french };
        IReadOnlyList<LanguageRow> rows = Selector(settings).Rows;
        List<string> changes = [];
        rows.ToList().ForEach(row =>
            row.PropertyChanged += (_, change) => changes.Add($"{row.Choice.Code} {change.PropertyName}"));
        Assert.That(CheckedCodes(rows), Is.EqualTo((string[])[_french]));
        settings.Language = _german;
        Assert.That(CheckedCodes(rows), Is.EqualTo((string[])[_german]));
        Assert.That(changes, Is.EquivalentTo((string[])[
            $"{_french} {nameof(ILanguageRow.IsCurrent)}", $"{_german} {nameof(ILanguageRow.IsCurrent)}"]));
    }

    /// <summary>
    /// A saved code that the list does not hold puts the check mark on English only.
    /// </summary>
    [Test]
    public void UnknownSavedCodeChecksEnglish() =>
        Assert.That(CheckedCodes(Selector(new() { Language = _unknownCode }).Rows),
            Is.EqualTo((string[])[SetupSettings.English]));

    /// <summary>
    /// The language rows report a move of the check mark once, and no change of the code that leaves it in place.
    /// </summary>
    [Test]
    public void CurrentChangedReportsOnlyAMove() {
        SetupSettings settings = new();
        ILanguageRows rows = Rows(settings);
        int moves = 0;
        rows.CurrentChanged += (_, _) => moves++;
        settings.Language = _unknownCode;
        Assert.That(moves, Is.Zero);
        settings.Language = _german;
        Assert.That(moves, Is.EqualTo(1));
    }

    /// <summary>
    /// Choosing a row writes the code of its language into the Setup settings, and the check mark moves to the row.
    /// </summary>
    [Test]
    public void ChosenRowGetsTheCheckMark() {
        SetupSettings settings = new();
        LanguageRows rows = Rows(settings);
        rows.Choose(RowOf(rows.Rows, _german));
        Assert.That(settings.Language, Is.EqualTo(_german));
        Assert.That(CheckedCodes(rows.Rows), Is.EqualTo((string[])[_german]));
        Assert.That(rows.Current, Is.SameAs(RowOf(rows.Rows, _german)));
    }

    /// <summary>
    /// Choosing a row of other language rows fails and leaves the selected language as it was.
    /// </summary>
    [Test]
    public void RowOfOtherRowsCannotBeChosen() {
        SetupSettings settings = new();
        LanguageRows rows = Rows(settings);
        LanguageRow otherRow = RowOf(Rows(new()).Rows, _german);
        Assert.Throws<InvalidOperationException>(() => rows.Choose(otherRow));
        Assert.That(settings.Language, Is.EqualTo(SetupSettings.English));
    }
}