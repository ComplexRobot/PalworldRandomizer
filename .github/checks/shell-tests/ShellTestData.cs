using PalworldRandomizer.Localization;
using PalworldRandomizer.Presentation.Localization;
using PalworldRandomizer.Settings;
using PalworldRandomizer.Views;

namespace ShellTests;

/// <summary>
/// Data for the tests of the shell: a version, the app's own texts, the app's own texts with a made-up German beside
/// them, and the address of each flag picture.
/// </summary>
public static class ShellTestData {
    /// <summary>
    /// A version that a shell of the tests is handed.
    /// </summary>
    public const string Version = "1.2.3-test";

    /// <summary>
    /// The code of the made-up German.
    /// </summary>
    public const string German = "de";

    /// <summary>
    /// The texts that the made-up German has. Every other key falls back to English.
    /// </summary>
    private const string GermanTexts =
        "NewTabPageName: Neuer Tab\nSettingsPageName: Einstellungen\nDesktopBuild: Arbeitsplatz\n";

    /// <summary>
    /// The app's own texts in English.
    /// </summary>
    public static ILocalizedTexts English() => new LocalizedTexts(new Texts(new(), LocaleFiles.Read()));

    /// <summary>
    /// The app's own texts and the made-up German, following the language of <paramref name="settings"/>.
    /// </summary>
    public static ILocalizedTexts WithGerman(SetupSettings settings) =>
        new LocalizedTexts(new Texts(settings, LocaleFiles.Read().Append(new(German, GermanTexts)).ToDictionary()));

    /// <summary>
    /// The address of the flag picture of <paramref name="countryCode"/> among the resources of the assembly that
    /// holds the <see cref="ElementRenderer"/>, where the renderer reads the pictures of the tree.
    /// </summary>
    public static Uri FlagAddress(string countryCode) =>
        new($"avares://{typeof(ElementRenderer).Assembly.GetName().Name}/Resources/Flags/{countryCode}.png");
}