using Avalonia;
using Avalonia.Controls;
using Avalonia.Headless.NUnit;
using Avalonia.Input;
using Avalonia.Media;
using Avalonia.Media.Imaging;
using Avalonia.VisualTree;
using NUnit.Framework;
using PalworldRandomizer.Localization;
using PalworldRandomizer.Presentation.Localization;
using PalworldRandomizer.Presentation.ViewModels;
using PalworldRandomizer.Settings;
using PalworldRandomizer.Views;

namespace ShellTests;

/// <summary>
/// Headless tests of the main view of a test shell: what it holds and where, alone as the browser shows it and in the
/// desktop window.
/// </summary>
public sealed class MainViewTests {
    /// <summary>
    /// The width of the test windows.
    /// </summary>
    private const double WindowWidth = 1000;

    /// <summary>
    /// The height of the test windows.
    /// </summary>
    private const double WindowHeight = 600;

    /// <summary>
    /// The code of the made-up German, which the language list also holds.
    /// </summary>
    private const string German = ShellTestData.German;

    /// <summary>
    /// The app icon comes before the first tab in the strip's first row, drawn from the icon file at its largest size,
    /// in the main view alone.
    /// </summary>
    [AvaloniaTest]
    public void AppIconComesBeforeTheFirstTabInTheMainViewAlone() =>
        AssertAppIconComesBeforeTheFirstTab(ShownMainView.Alone(EnglishShell(), WindowWidth, WindowHeight));

    /// <summary>
    /// The app icon comes before the first tab in the main view of the desktop window too.
    /// </summary>
    [AvaloniaTest]
    public void AppIconComesBeforeTheFirstTabInTheWindow() =>
        AssertAppIconComesBeforeTheFirstTab(ShownMainView.InMainWindow(EnglishShell(), WindowWidth, WindowHeight));

    /// <summary>
    /// The status bar lies along the bottom of the main view, below the page, and holds no text.
    /// </summary>
    [AvaloniaTest]
    public void StatusBarIsThereWithNoText() {
        var shown = ShownMainView.Alone(EnglishShell(), WindowWidth, WindowHeight);
        Border statusBar = shown.Named<Border>("StatusBar");
        Rect bar = shown.BoundsOf(statusBar);
        Assert.That(bar.Height, Is.GreaterThan(0));
        Assert.That(bar.Bottom, Is.EqualTo(shown.BoundsOf(shown.View).Bottom));
        Assert.That(bar.Top, Is.GreaterThanOrEqualTo(shown.BoundsOf(shown.Named<ContentControl>("Page")).Bottom));
        Assert.That(statusBar.Child, Is.Null);
    }

    /// <summary>
    /// The language selector, the gear and the desktop window's controls sit at the right end of the strip's first
    /// row, in that order.
    /// </summary>
    [AvaloniaTest]
    public void ControlsSitAtTheRightEndOfTheFirstRow() {
        var shown = ShownMainView.InMainWindow(EnglishShell(), WindowWidth, WindowHeight);
        Rect selector = shown.BoundsOf(shown.View.GetVisualDescendants().OfType<LanguageSelectorView>().Single());
        Rect gear = shown.BoundsOf(shown.Named<Button>("Gear"));
        Rect handle = shown.BoundsOf((Visual)shown.View.WindowControls!);
        Rect plus = shown.BoundsOf(shown.Plus);
        Assert.That(new[] { selector, gear, handle }, Has.All.Matches<Rect>(control =>
            control.Top >= 0 && control.Bottom <= TabStripView.RowHeight && control.Left > plus.Right));
        Assert.That(selector.Right, Is.LessThanOrEqualTo(gear.Left));
        Assert.That(gear.Right, Is.LessThanOrEqualTo(handle.Left));
    }

    /// <summary>
    /// The title bar height of the desktop window is the height of the strip's first row, which every entry has.
    /// </summary>
    [AvaloniaTest]
    public void TitleBarHeightMatchesTheFirstRow() {
        var shown = ShownMainView.InMainWindow(EnglishShell(), WindowWidth, WindowHeight);
        Assert.That(shown.Window.ExtendClientAreaTitleBarHeightHint, Is.EqualTo(TabStripView.RowHeight));
        Assert.That(shown.Entries.Select(entry => entry.Bounds.Height), Has.All.EqualTo(TabStripView.RowHeight));
        Assert.That(shown.BoundsOf(shown.Entries[0]).Top, Is.Zero);
    }

    /// <summary>
    /// No control of the main view has a tooltip.
    /// </summary>
    [AvaloniaTest]
    public void NoControlHasATooltip() {
        var shown = ShownMainView.InMainWindow(EnglishShell(), WindowWidth, WindowHeight);
        shown.Shell.OpenSettingsCommand.Execute(null);
        shown.Shell.CloseTabCommand.Execute((ITabViewModel)shown.Shell.Entries[0]);
        shown.Settle();
        List<Control> controls = [.. shown.View.GetVisualDescendants().OfType<Control>()];
        Assert.That(controls.Where(control => ToolTip.GetTip(control) is { }), Is.Empty);
    }

    /// <summary>
    /// With a made-up second language, a choice in the language selector changes the title of the tab on screen and
    /// the flag on the selector's button.
    /// </summary>
    [AvaloniaTest]
    public void LanguageChoiceChangesTheTextsOnScreenAndTheFlag() {
        SetupSettings settings = new();
        ILocalizedTexts texts = ShellTestData.WithGerman(settings);
        LanguageSelectorViewModel selector = new(settings, new LanguageList());
        var shown = ShownMainView.Alone(
            TestShell.Create(texts, ShellTestData.Version, BuildKind.Desktop, selector), WindowWidth, WindowHeight);
        LanguageSelectorView selectorView = shown.View.GetVisualDescendants().OfType<LanguageSelectorView>().Single();
        Button button = selectorView.FindControl<Button>("LanguageButton")!;
        IImage englishFlag = FlagOf(button);
        Assert.That(TabTitles(shown), Is.EqualTo((string[])[texts["NewTabPageName"]]));
        shown.Click(button);
        shown.Click(selectorView.FindControl<ItemsControl>("ChoiceList")!.GetVisualDescendants().OfType<Button>()
            .Single(row => ((LanguageChoice)row.DataContext!).Code == German));
        Assert.That(TabTitles(shown), Is.EqualTo((string[])["Neuer Tab"]));
        Assert.That(FlagOf(button), Is.Not.SameAs(englishFlag));
        Assert.That(selector.CurrentChoice.Code, Is.EqualTo(German));
    }

    /// <summary>
    /// The title row lies under the strip, below its last row, and shows the title of the selected tab, which follows
    /// a click on another tab.
    /// </summary>
    [AvaloniaTest]
    public void TitleRowFollowsTheSelectedTab() {
        var shown = ShownMainView.Alone(EnglishShell(), WindowWidth, WindowHeight);
        shown.Click(shown.Named<Button>("Gear"));
        TitleRowView titleRow = shown.Named<TitleRowView>("TitleRow");
        TextBlock title = titleRow.FindControl<TextBlock>("TabTitle")!;
        double lastRowBottom = shown.Entries.Max(entry => shown.BoundsOf(entry).Bottom);
        Assert.That(shown.BoundsOf(titleRow).Top, Is.GreaterThanOrEqualTo(lastRowBottom));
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
        var shown = ShownMainView.Alone(EnglishShell(), WindowWidth, WindowHeight);
        shown.Shell.SelectedTab.Page.History.Add(new("Second"));
        shown.Settle();
        Rect buttons = shown.BoundsOf(shown.Named<NavigationButtonsView>("NavigationButtons"));
        Rect titleRow = shown.BoundsOf(shown.Named<TitleRowView>("TitleRow"));
        Assert.That(buttons.Height, Is.GreaterThan(0));
        Assert.That(buttons.Top, Is.GreaterThanOrEqualTo(titleRow.Bottom));
        Assert.That(buttons.Bottom, Is.LessThanOrEqualTo(shown.BoundsOf(shown.Named<ContentControl>("Page")).Top));
    }

    /// <summary>
    /// Ctrl+T in the main view adds a tab after the last entry and selects it.
    /// </summary>
    [AvaloniaTest]
    public void CtrlTAddsATab() {
        var shown = ShownMainView.Alone(EnglishShell(), WindowWidth, WindowHeight);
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
    private static void AssertAppIconComesBeforeTheFirstTab(ShownMainView shown) {
        Image icon = shown.Named<Image>("AppIcon");
        Rect iconBounds = shown.BoundsOf(icon);
        Rect firstTab = shown.BoundsOf(shown.Entries[0]);
        Assert.That(((Bitmap)icon.Source!).PixelSize, Is.EqualTo(new PixelSize(256, 256)));
        Assert.That(iconBounds.Width, Is.GreaterThan(0));
        Assert.That(iconBounds.Right, Is.LessThanOrEqualTo(firstTab.Left));
        Assert.That(iconBounds.Top, Is.GreaterThanOrEqualTo(firstTab.Top));
        Assert.That(iconBounds.Bottom, Is.LessThanOrEqualTo(firstTab.Bottom));
    }

    /// <summary>
    /// The picture that the language selector's <paramref name="button"/> shows.
    /// </summary>
    private static IImage FlagOf(Button button) => button.GetVisualDescendants().OfType<Image>().Single().Source!;

    /// <summary>
    /// The titles that the tabs of the strip of <paramref name="shown"/> show, in their order.
    /// </summary>
    private static List<string?> TabTitles(ShownMainView shown) => [.. shown.Entries
        .Where(entry => ShownMainView.EntryOf(entry) is ITabViewModel)
        .Select(entry => entry.GetVisualDescendants().OfType<TextBlock>().Single(text => text.IsEffectivelyVisible))
        .Select(title => title.Text)];

    /// <summary>
    /// A new English desktop shell.
    /// </summary>
    private static TestShell EnglishShell() =>
        TestShell.Create(ShellTestData.English(), ShellTestData.Version, BuildKind.Desktop);
}