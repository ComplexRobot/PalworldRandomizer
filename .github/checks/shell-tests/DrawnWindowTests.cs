using Avalonia;
using Avalonia.Controls;
using Avalonia.Headless.NUnit;
using Avalonia.Input;
using Avalonia.Media;
using Avalonia.Media.Imaging;
using Avalonia.VisualTree;
using NUnit.Framework;
using PalworldRandomizer.Avalonia;
using PalworldRandomizer.Core.Localization;
using PalworldRandomizer.Core.Settings;
using PalworldRandomizer.Presentation.Elements;
using PalworldRandomizer.Presentation.Localization;
using PalworldRandomizer.Presentation.ViewModels;

namespace ShellTests;

/// <summary>
/// Headless tests of the drawn window's tree of a test shell: what it holds and where, alone as the browser shows it
/// and in the desktop window.
/// </summary>
public sealed class DrawnWindowTests {
    /// <summary>
    /// The width of the test windows.
    /// </summary>
    private const double _windowWidth = 1000;

    /// <summary>
    /// The height of the test windows.
    /// </summary>
    private const double _windowHeight = 600;

    /// <summary>
    /// The code of the made-up German, which the language list also holds.
    /// </summary>
    private const string _german = ShellTestData.German;

    /// <summary>
    /// The app icon comes before the first tab in the strip's first row, drawn from the icon file at its largest size,
    /// in the content alone.
    /// </summary>
    [AvaloniaTest]
    public void AppIconComesBeforeTheFirstTabInTheContentAlone() =>
        AssertAppIconComesBeforeTheFirstTab(ShownWindow.Alone(EnglishShell(), _windowWidth, _windowHeight));

    /// <summary>
    /// The app icon comes before the first tab in the content of the desktop window too.
    /// </summary>
    [AvaloniaTest]
    public void AppIconComesBeforeTheFirstTabInTheWindow() =>
        AssertAppIconComesBeforeTheFirstTab(ShownWindow.InMainWindow(EnglishShell(), _windowWidth, _windowHeight));

    /// <summary>
    /// The status bar lies along the bottom of the content, below the page, and holds no text.
    /// </summary>
    [AvaloniaTest]
    public void StatusBarIsThereWithNoText() {
        var shown = ShownWindow.Alone(EnglishShell(), _windowWidth, _windowHeight);
        Border statusBar = shown.Drawn<Border>(shown.StatusBar);
        Rect bar = shown.BoundsOf(statusBar);
        Assert.That(bar.Height, Is.GreaterThan(0));
        Assert.That(bar.Bottom, Is.EqualTo(shown.BoundsOf(shown.Content).Bottom));
        Assert.That(bar.Top, Is.GreaterThanOrEqualTo(shown.BoundsOf(shown.Drawn<Control>(shown.PageSlot)).Bottom));
        Assert.That(statusBar.GetVisualDescendants().OfType<TextBlock>(), Is.Empty);
    }

    /// <summary>
    /// The language button, the gear and the desktop window's move handle sit at the right end of the strip's first
    /// row, in that order.
    /// </summary>
    [AvaloniaTest]
    public void ControlsSitAtTheRightEndOfTheFirstRow() {
        var shown = ShownWindow.InMainWindow(EnglishShell(), _windowWidth, _windowHeight);
        Rect languageButton = shown.BoundsOf(shown.ButtonOf(shown.Header.LanguageButton));
        Rect gear = shown.BoundsOf(shown.ButtonOf(shown.Header.SettingsButton));
        Rect handle = shown.BoundsOf(shown.Window.GetVisualDescendants().OfType<WindowMoveHandle>().Single());
        Rect plus = shown.BoundsOf(shown.Plus);
        Assert.That(new[] { languageButton, gear, handle }, Has.All.Matches<Rect>(control =>
            control.Top >= 0 && control.Bottom <= StripView.RowHeight && control.Left > plus.Right));
        Assert.That(languageButton.Right, Is.LessThanOrEqualTo(gear.Left));
        Assert.That(gear.Right, Is.LessThanOrEqualTo(handle.Left));
    }

    /// <summary>
    /// The title bar height of the desktop window is the height of the strip's first row, which every entry has.
    /// </summary>
    [AvaloniaTest]
    public void TitleBarHeightMatchesTheFirstRow() {
        var shown = ShownWindow.InMainWindow(EnglishShell(), _windowWidth, _windowHeight);
        Assert.That(shown.Window.ExtendClientAreaTitleBarHeightHint, Is.EqualTo(StripView.RowHeight));
        Assert.That(shown.Entries.Select(entry => entry.Bounds.Height), Has.All.EqualTo(StripView.RowHeight));
        Assert.That(shown.BoundsOf(shown.Entries[0]).Top, Is.Zero);
    }

    /// <summary>
    /// No control of the drawn content has a tooltip.
    /// </summary>
    [AvaloniaTest]
    public void NoControlHasATooltip() {
        var shown = ShownWindow.InMainWindow(EnglishShell(), _windowWidth, _windowHeight);
        shown.Shell.OpenSettingsCommand.Execute(null);
        shown.Shell.CloseTabCommand.Execute((ITabViewModel)shown.Shell.Entries[0]);
        shown.Settle();
        List<Control> controls = [.. shown.Content.GetVisualDescendants().OfType<Control>()];
        Assert.That(controls.Where(control => ToolTip.GetTip(control) is { }), Is.Empty);
    }

    /// <summary>
    /// With a made-up second language, a choice in the language button's list changes the title of the tab on screen
    /// and the flag on the button.
    /// </summary>
    [AvaloniaTest]
    public void LanguageChoiceChangesTheTextsOnScreenAndTheFlag() {
        SetupSettings settings = new();
        ILocalizedTexts texts = ShellTestData.WithGerman(settings);
        LanguageSelectorViewModel selector = new(settings, new LanguageList());
        var shown = ShownWindow.Alone(
            TestShell.Create(texts, ShellTestData.Version, BuildKind.Desktop, selector), _windowWidth, _windowHeight);
        Button button = shown.ButtonOf(shown.Header.LanguageButton);
        IImage englishFlag = FlagOf(button);
        Assert.That(TabTitles(shown), Is.EqualTo((string[])[texts["NewTabPageName"]]));
        shown.Click(button);
        int germanRow = selector.Rows.Select(row => row.Choice.Code).ToList().IndexOf(_german);
        shown.Click(shown.RowOf(shown.Header.LanguageButton.PopUp!.Items[germanRow]));
        Assert.That(TabTitles(shown), Is.EqualTo((string[])["Neuer Tab"]));
        Assert.That(FlagOf(button), Is.Not.SameAs(englishFlag));
        Assert.That(selector.CurrentChoice.Code, Is.EqualTo(_german));
    }

    /// <summary>
    /// The title row lies under the strip, below its last row, and shows the title of the selected tab, which follows
    /// a click on another tab.
    /// </summary>
    [AvaloniaTest]
    public void TitleRowFollowsTheSelectedTab() {
        var shown = ShownWindow.Alone(EnglishShell(), _windowWidth, _windowHeight);
        shown.Click(shown.ButtonOf(shown.Header.SettingsButton));
        TextBlock title = shown.TextOf((TextElement)shown.TitleRow.Children[1]);
        double lastRowBottom = shown.Entries.Max(entry => shown.BoundsOf(entry).Bottom);
        Assert.That(shown.BoundsOf(shown.Drawn<Control>(shown.TitleRow)).Top, Is.GreaterThanOrEqualTo(lastRowBottom));
        Assert.That(title.Text, Is.EqualTo(shown.Shell.SelectedTab.Title));
        shown.Click(shown.EntryFor(shown.Shell.Entries[0]));
        Assert.That(title.Text, Is.EqualTo(((ITabViewModel)shown.Shell.Entries[0]).Title));
        Assert.That(title.Text, Is.Not.EqualTo(((ITabViewModel)shown.Shell.Entries[1]).Title));
    }

    /// <summary>
    /// The back and forward buttons sit at the top of the page area, above the page and below the title row.
    /// </summary>
    [AvaloniaTest]
    public void HistoryButtonsSitAtTheTopOfThePageArea() {
        var shown = ShownWindow.Alone(EnglishShell(), _windowWidth, _windowHeight);
        shown.Shell.SelectedTab.Page.History.Add(new("Second"));
        shown.Settle();
        Rect buttons = shown.BoundsOf(shown.Drawn<Control>(shown.HistoryButtons));
        Rect titleRow = shown.BoundsOf(shown.Drawn<Control>(shown.TitleRow));
        Assert.That(buttons.Height, Is.GreaterThan(0));
        Assert.That(buttons.Top, Is.GreaterThanOrEqualTo(titleRow.Bottom));
        Assert.That(buttons.Bottom, Is.LessThanOrEqualTo(shown.BoundsOf(shown.Drawn<Control>(shown.PageSlot)).Top));
    }

    /// <summary>
    /// Ctrl+T in the drawn content adds a tab after the last entry and selects it.
    /// </summary>
    [AvaloniaTest]
    public void CtrlTAddsATab() {
        var shown = ShownWindow.Alone(EnglishShell(), _windowWidth, _windowHeight);
        TestInput.Press(shown.Window, Key.T, RawInputModifiers.Control);
        shown.Settle();
        Assert.That(shown.Shell.Entries, Has.Count.EqualTo(2));
        Assert.That(shown.Shell.SelectedTab, Is.SameAs(shown.Shell.Entries[^1]));
        Assert.That(shown.Entries, Has.Count.EqualTo(3));
    }

    /// <summary>
    /// Asserts that the app icon of <paramref name="shown"/> is drawn from the icon file at its largest size and sits
    /// in the strip's first row, wholly left of the first tab.
    /// </summary>
    private static void AssertAppIconComesBeforeTheFirstTab(ShownWindow shown) {
        Image icon = shown.Drawn<Image>(shown.Header.Strip.Leading);
        Rect iconBounds = shown.BoundsOf(icon);
        Rect firstTab = shown.BoundsOf(shown.Entries[0]);
        Assert.That(((Bitmap)icon.Source!).PixelSize, Is.EqualTo(new PixelSize(256, 256)));
        Assert.That(iconBounds.Width, Is.GreaterThan(0));
        Assert.That(iconBounds.Right, Is.LessThanOrEqualTo(firstTab.Left));
        Assert.That(iconBounds.Top, Is.GreaterThanOrEqualTo(firstTab.Top));
        Assert.That(iconBounds.Bottom, Is.LessThanOrEqualTo(firstTab.Bottom));
    }

    /// <summary>
    /// The picture that the language button <paramref name="button"/> shows.
    /// </summary>
    private static IImage FlagOf(Button button) => button.GetVisualDescendants().OfType<Image>().Single().Source!;

    /// <summary>
    /// The titles that the tabs of the strip of <paramref name="shown"/> show, in their order.
    /// </summary>
    private static List<string?> TabTitles(ShownWindow shown) => [.. shown.Entries
        .Where(entry => shown.EntryOf(entry) is ITabViewModel)
        .Select(entry => (ContainerElement)shown.Header.Strip.ContentOf(shown.StripEntryOf(entry)))
        .Select(content => (ContainerElement)content.Children[0])
        .Select(tab => shown.TextOf(tab.Children.OfType<TextElement>().Single()).Text)];

    /// <summary>
    /// A new English desktop shell.
    /// </summary>
    private static TestShell EnglishShell() =>
        TestShell.Create(ShellTestData.English(), ShellTestData.Version, BuildKind.Desktop);
}