using PalworldRandomizer.Core.Localization;
using PalworldRandomizer.Core.Settings;
using PalworldRandomizer.Presentation.Localization;
using PalworldRandomizer.Presentation.ViewModels;

namespace ServicesTests;

/// <summary>
/// Makes shells for the tests.
/// </summary>
internal static class EnglishShell {
    /// <summary>
    /// English texts for the shell.
    /// </summary>
    private const string _english = "WindowTitle: Palworld Randomizer\nNewTabPageName: New Tab\n"
        + "SettingsPageName: Settings\nDesktopBuild: Desktop\n";

    /// <summary>
    /// The version of the build that the shell shows.
    /// </summary>
    private const string _version = "1.2.3";

    /// <summary>
    /// A shell with one tab on the English texts.
    /// </summary>
    public static ShellViewModel New() {
        SetupSettings settings = new();
        LocalizedTexts texts = new(new Texts(settings, new Dictionary<string, string> { ["en"] = _english }));
        return new(texts, new LanguageSelectorViewModel(settings, new LanguageList()), TimeProvider.System, _version,
            BuildKind.Desktop);
    }
}