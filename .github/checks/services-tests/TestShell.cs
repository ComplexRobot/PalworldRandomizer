using Microsoft.Extensions.Time.Testing;
using PalworldRandomizer.Core.Localization;
using PalworldRandomizer.Presentation.Localization;
using PalworldRandomizer.Presentation.ViewModels;

namespace ServicesTests;

/// <summary>
/// A shell made for a test, the fake clock it runs on and the texts it shows.
/// </summary>
public sealed class TestShell(ShellViewModel shell, FakeTimeProvider clock, ILocalizedTexts texts) {
    /// <summary>
    /// The shell.
    /// </summary>
    public ShellViewModel Shell { get; } = shell;

    /// <summary>
    /// The clock the shell runs on, which a test moves on by hand.
    /// </summary>
    public FakeTimeProvider Clock { get; } = clock;

    /// <summary>
    /// The texts the shell shows.
    /// </summary>
    public ILocalizedTexts Texts { get; } = texts;

    /// <summary>
    /// A shell in the language of <paramref name="texts"/> that shows <paramref name="version"/> and the word for
    /// <paramref name="buildKind"/>, on a fake clock of its own. It holds <paramref name="languageSelector"/>, or
    /// without one a selector of the app's languages on settings of its own.
    /// </summary>
    public static TestShell Create(ILocalizedTexts texts, string version, BuildKind buildKind,
        ILanguageSelectorViewModel? languageSelector = null) {
        FakeTimeProvider clock = new();
        ILanguageSelectorViewModel selector =
            languageSelector ?? new LanguageSelectorViewModel(new(), new LanguageList());
        return new(new(texts, selector, clock, version, buildKind), clock, texts);
    }
}