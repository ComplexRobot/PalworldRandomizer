using NUnit.Framework;
using PalworldRandomizer.Localization;
using PalworldRandomizer.Presentation.Input;
using PalworldRandomizer.Presentation.Localization;
using PalworldRandomizer.Presentation.Strip;
using PalworldRandomizer.Presentation.ViewModels;
using PalworldRandomizer.Settings;

namespace ServicesTests;

/// <summary>
/// Tests of the released pointer buttons that a UI hands to the tab strip of a shell with two tabs.
/// </summary>
public sealed class TabStripPointerTests {
    /// <summary>
    /// The version that the shell shows.
    /// </summary>
    private const string Version = "1.2.3-test";

    /// <summary>
    /// A release of the middle button over a tab closes the tab.
    /// </summary>
    [Test]
    public void AMiddleReleaseOverATabClosesIt() {
        ShellViewModel shell = NewShell();
        StripEntry entry = shell.TabStrip.Entries[0];
        shell.TabStrip.ReleaseButton(PointerButton.Middle, new(0, 0), entry);
        Assert.That(shell.Entries, Does.Not.Contain(entry.Tab));
    }

    /// <summary>
    /// A release of the left button over a tab leaves the tab open.
    /// </summary>
    [Test]
    public void ALeftReleaseOverATabLeavesItOpen() {
        ShellViewModel shell = NewShell();
        StripEntry entry = shell.TabStrip.Entries[0];
        shell.TabStrip.ReleaseButton(PointerButton.Left, new(0, 0), entry);
        Assert.That(shell.Entries, Does.Contain(entry.Tab));
    }

    /// <summary>
    /// A new shell with the app's texts and languages and a second tab.
    /// </summary>
    private static ShellViewModel NewShell() {
        SetupSettings settings = new();
        ShellViewModel shell = new(new LocalizedTexts(new Texts(settings, LocaleFiles.Read())),
            new LanguageSelectorViewModel(settings, new LanguageList()), TimeProvider.System, Version,
            BuildKind.Desktop);
        shell.NewTabCommand.Execute(null);
        return shell;
    }
}