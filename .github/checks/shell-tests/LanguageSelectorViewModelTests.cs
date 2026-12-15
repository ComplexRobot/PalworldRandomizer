using NUnit.Framework;
using PalworldRandomizer.Localization;
using PalworldRandomizer.Presentation.ViewModels;
using PalworldRandomizer.Settings;

namespace ShellTests;

/// <summary>
/// Plain tests of the language selector's view model on the real language list.
/// </summary>
public sealed class LanguageSelectorViewModelTests {
    /// <summary>
    /// The code of French in the language list.
    /// </summary>
    private const string French = "fr";

    /// <summary>
    /// The code of German in the language list, the made-up second language of the texts.
    /// </summary>
    private const string German = "de";

    /// <summary>
    /// A language code that the language list does not hold.
    /// </summary>
    private const string UnknownCode = "xx";

    /// <summary>
    /// English texts for the tests.
    /// </summary>
    private const string EnglishTexts = "Greeting: Hello\n";

    /// <summary>
    /// German texts for the tests.
    /// </summary>
    private const string GermanTexts = "Greeting: Hallo\n";

    /// <summary>
    /// A view model on the real language list that follows <paramref name="settings"/>.
    /// </summary>
    private static LanguageSelectorViewModel Selector(SetupSettings settings) => new(settings, new LanguageList());

    /// <summary>
    /// Runs the command that chooses the language of <paramref name="code"/>.
    /// </summary>
    private static void Choose(LanguageSelectorViewModel selector, string code) =>
        selector.ChooseCommand.Execute(selector.Choices.Single(choice => choice.Code == code));

    /// <summary>
    /// A settings store on <paramref name="folder"/>.
    /// </summary>
    private static SettingsStore Store(string folder) => new(new FileSettingsStorage(folder));

    /// <summary>
    /// The choices are the languages of the list, in its order.
    /// </summary>
    [Test]
    public void ChoicesAreTheListedLanguagesInOrder() =>
        Assert.That(Selector(new()).Choices.Select(choice => choice.Code),
            Is.EqualTo(new LanguageList().Read().Select(choice => choice.Code)));

    /// <summary>
    /// A choice writes its code into the Setup settings, and a second settings store reads it back from the file.
    /// </summary>
    [Test]
    public void ChoiceWritesItsCodeIntoTheSavedSettings() {
        string folder = Path.Combine(Path.GetTempPath(), Path.GetRandomFileName());

        try {
            SetupSettings settings = Store(folder).Load<SetupSettings>(SetupSettings.FileName);
            Choose(Selector(settings), German);
            Assert.That(settings.Language, Is.EqualTo(German));
            Assert.That(Store(folder).Load<SetupSettings>(SetupSettings.FileName).Language, Is.EqualTo(German));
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
            new Dictionary<string, string> { [SetupSettings.English] = EnglishTexts, [German] = GermanTexts });
        Assert.That(texts["Greeting"], Is.EqualTo("Hello"));
        Choose(Selector(settings), German);
        Assert.That(texts["Greeting"], Is.EqualTo("Hallo"));
    }

    /// <summary>
    /// The current choice is the one of the saved code, follows a change of it and reports the change.
    /// </summary>
    [Test]
    public void CurrentChoiceFollowsTheSavedCode() {
        SetupSettings settings = new() { Language = French };
        LanguageSelectorViewModel selector = Selector(settings);
        List<string?> changes = [];
        selector.PropertyChanged += (_, change) => changes.Add(change.PropertyName);
        Assert.That(selector.CurrentChoice.Code, Is.EqualTo(French));
        settings.Language = German;
        Assert.That(selector.CurrentChoice.Code, Is.EqualTo(German));
        Assert.That(changes, Is.EqualTo((List<string?>)[nameof(ILanguageSelectorViewModel.CurrentChoice)]));
    }

    /// <summary>
    /// A saved code that the list does not hold shows English as the current choice.
    /// </summary>
    [Test]
    public void UnknownSavedCodeShowsEnglish() =>
        Assert.That(Selector(new() { Language = UnknownCode }).CurrentChoice.Code, Is.EqualTo(SetupSettings.English));
}