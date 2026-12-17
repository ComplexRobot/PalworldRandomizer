using PalworldRandomizer.Avalonia;
using PalworldRandomizer.Core.Localization;
using PalworldRandomizer.Core.Settings;
using PalworldRandomizer.Presentation.Localization;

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
    private const string _germanTexts =
        "NewTabPageName: Neuer Tab\nSettingsPageName: Einstellungen\nDesktopBuild: Arbeitsplatz\n";

    /// <summary>
    /// The app's own texts in English.
    /// </summary>
    public static ILocalizedTexts English() => new LocalizedTexts(new Texts(new(), LocaleFiles.Read()));

    /// <summary>
    /// The app's own texts and the made-up German, following the language of <paramref name="settings"/>.
    /// </summary>
    public static ILocalizedTexts WithGerman(SetupSettings settings) =>
        new LocalizedTexts(new Texts(settings, LocaleFiles.Read().Append(new(German, _germanTexts)).ToDictionary()));

    /// <summary>
    /// The address of the flag picture of <paramref name="countryCode"/> among the resources of the assembly that
    /// holds the <see cref="FrameworkDrawing"/>, where the drawing reads the pictures of the tree.
    /// </summary>
    public static Uri FlagAddress(string countryCode) =>
        new($"avares://{typeof(FrameworkDrawing).Assembly.GetName().Name}/Resources/Flags/{countryCode}.png");
}