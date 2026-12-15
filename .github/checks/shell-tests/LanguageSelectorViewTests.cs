using Avalonia;
using Avalonia.Controls;
using Avalonia.Controls.Primitives;
using Avalonia.Headless;
using Avalonia.Headless.NUnit;
using Avalonia.Input;
using Avalonia.Layout;
using Avalonia.Media.Imaging;
using Avalonia.Platform;
using Avalonia.Threading;
using Avalonia.VisualTree;
using FluentIcons.Avalonia;
using FluentIcons.Common;
using NUnit.Framework;
using PalworldRandomizer.Localization;
using PalworldRandomizer.Presentation.ViewModels;
using PalworldRandomizer.Settings;
using PalworldRandomizer.Views;

namespace ShellTests;

/// <summary>
/// Headless tests of the language selector's view alone, in a test window of the real app.
/// </summary>
public sealed class LanguageSelectorViewTests {
    /// <summary>
    /// The width of the test window.
    /// </summary>
    private const double WindowWidth = 400;

    /// <summary>
    /// A window height with room for every row of the list.
    /// </summary>
    private const double RoomyHeight = 1200;

    /// <summary>
    /// A window height with room for only a few rows of the list.
    /// </summary>
    private const double CrampedHeight = 200;

    /// <summary>
    /// The code of German in the language list.
    /// </summary>
    private const string German = "de";

    /// <summary>
    /// The button shows the flag of the current language and a chevron, and nothing opens before a click.
    /// </summary>
    [AvaloniaTest]
    public void ButtonDrawsAFlagAndAChevron() {
        var selector = Selector.Show(RoomyHeight);
        Image flag = selector.ButtonFlag();
        Assert.That(flag.Bounds.Width, Is.GreaterThan(0));
        Assert.That(Pixels(flag), Is.EqualTo(FlagPixels(selector.ViewModel.CurrentChoice.CountryCode)));
        SymbolIcon chevron = selector.View.GetVisualDescendants().OfType<SymbolIcon>().Single();
        Assert.That(chevron.Symbol, Is.EqualTo(Symbol.ChevronDown));
        Assert.That(chevron.Bounds.Width, Is.GreaterThan(0));
    }

    /// <summary>
    /// A click on the button opens the list with one row per language, each with its flag and its name.
    /// </summary>
    [AvaloniaTest]
    public void ListShowsEveryLanguageWithItsFlag() {
        var selector = Selector.Show(RoomyHeight);
        selector.OpenList();
        List<Button> rows = selector.Rows();
        Assert.That(rows.Select(row => row.DataContext),
            Is.EqualTo(selector.ViewModel.Rows.Select(languageRow => languageRow.Choice)));
        rows.ForEach(row => {
            var choice = (LanguageChoice)row.DataContext!;
            Assert.That(Pixels(row.GetVisualDescendants().OfType<Image>().Single()),
                Is.EqualTo(FlagPixels(choice.CountryCode)));
            Assert.That(row.GetVisualDescendants().OfType<TextBlock>().Single().Text, Is.EqualTo(choice.Name));
        });
    }

    /// <summary>
    /// One row has a check mark, the current one, and the mark moves to the row that a click chooses.
    /// </summary>
    [AvaloniaTest]
    public void CheckMarkMovesWithAChoice() {
        var selector = Selector.Show(RoomyHeight);
        selector.OpenList();
        Assert.That(selector.CheckedChoices(), Is.EqualTo((object[])[selector.ViewModel.CurrentChoice]));
        selector.Choose(German);
        Assert.That(selector.ListIsOpen(), Is.False);
        selector.OpenList();
        Assert.That(selector.CheckedChoices().Cast<LanguageChoice>().Select(choice => choice.Code),
            Is.EqualTo((string[])[German]));
    }

    /// <summary>
    /// The flag on the button changes to the flag of the chosen language.
    /// </summary>
    [AvaloniaTest]
    public void ButtonFlagFollowsAChoice() {
        var selector = Selector.Show(RoomyHeight);
        selector.OpenList();
        selector.Choose(German);
        Assert.That(selector.ViewModel.CurrentChoice.Code, Is.EqualTo(German));
        Assert.That(Pixels(selector.ButtonFlag()),
            Is.EqualTo(FlagPixels(selector.ViewModel.CurrentChoice.CountryCode)));
    }

    /// <summary>
    /// With too little room for every row the list shows a vertical scroll bar.
    /// </summary>
    [AvaloniaTest]
    public void ListShowsAScrollBarWithTooLittleRoom() {
        var selector = Selector.Show(CrampedHeight);
        selector.OpenList();
        Assert.That(selector.ListScrollBar().IsVisible, Is.True);
    }

    /// <summary>
    /// With room for every row the list shows no scroll bar.
    /// </summary>
    [AvaloniaTest]
    public void ListShowsNoScrollBarWithEnoughRoom() {
        var selector = Selector.Show(RoomyHeight);
        selector.OpenList();
        Assert.That(selector.ListScrollBar().IsVisible, Is.False);
    }

    /// <summary>
    /// The PNG encoding of the picture that <paramref name="image"/> shows.
    /// </summary>
    private static byte[] Pixels(Image image) => Encoded((Bitmap)image.Source!);

    /// <summary>
    /// The PNG encoding of the flag picture of <paramref name="countryCode"/>, read as the app reads it.
    /// </summary>
    private static byte[] FlagPixels(string countryCode) {
        using Bitmap flag = new(AssetLoader.Open(FlagConverter.Address(countryCode)));
        return Encoded(flag);
    }

    /// <summary>
    /// The PNG encoding of <paramref name="bitmap"/>, which is the same for the same pixels.
    /// </summary>
    private static byte[] Encoded(Bitmap bitmap) {
        using MemoryStream stream = new();
        bitmap.Save(stream, PngBitmapEncoderOptions.Default);
        return stream.ToArray();
    }

    /// <summary>
    /// A language selector view shown in a test window, with its view model.
    /// </summary>
    private sealed class Selector {
        /// <summary>
        /// Shows a new view for a new view model on English in a test window of <paramref name="height"/>.
        /// </summary>
        private Selector(double height) {
            ViewModel = new(new SetupSettings(), new LanguageList());
            View = new() { DataContext = ViewModel };
            Window = TestWindows.Show(View, WindowWidth, height);
            Settle();
        }

        /// <summary>
        /// The view model the view shows.
        /// </summary>
        public LanguageSelectorViewModel ViewModel { get; }

        /// <summary>
        /// The view.
        /// </summary>
        public LanguageSelectorView View { get; }

        /// <summary>
        /// The test window that holds the view.
        /// </summary>
        private Window Window { get; }

        /// <summary>
        /// The button that opens the list.
        /// </summary>
        private Button Button => View.FindControl<Button>("LanguageButton")!;

        /// <summary>
        /// The control that holds the rows of the list.
        /// </summary>
        private ItemsControl List => View.FindControl<ItemsControl>("ChoiceList")!;

        /// <summary>
        /// Shows a new selector in a test window of <paramref name="height"/>.
        /// </summary>
        public static Selector Show(double height) => new(height);

        /// <summary>
        /// The flag picture on the button.
        /// </summary>
        public Image ButtonFlag() => Button.GetVisualDescendants().OfType<Image>().Single();

        /// <summary>
        /// Clicks the button, which opens the list.
        /// </summary>
        public void OpenList() => Click(Button);

        /// <summary>
        /// True while the list is open.
        /// </summary>
        public bool ListIsOpen() => Button.Flyout!.IsOpen;

        /// <summary>
        /// The rows of the open list, in order.
        /// </summary>
        public List<Button> Rows() => [.. List.GetVisualDescendants().OfType<Button>()];

        /// <summary>
        /// Clicks the row of the language of <paramref name="code"/>.
        /// </summary>
        public void Choose(string code) => Click(Rows().Single(row => ((LanguageChoice)row.DataContext!).Code == code));

        /// <summary>
        /// The choices of the rows that show their check mark.
        /// </summary>
        public List<object?> CheckedChoices() => [.. List.GetVisualDescendants().OfType<SymbolIcon>()
            .Where(mark => mark.Symbol == Symbol.Checkmark && mark.IsVisible)
            .Select(mark => mark.FindAncestorOfType<Button>()!.DataContext)];

        /// <summary>
        /// The vertical scroll bar of the scroll viewer that holds the open list.
        /// </summary>
        public ScrollBar ListScrollBar() => List.FindAncestorOfType<ScrollViewer>()!.GetVisualDescendants()
            .OfType<ScrollBar>()
            .Single(bar => bar.Orientation == Orientation.Vertical);

        /// <summary>
        /// Presses and releases the left mouse button over the middle of <paramref name="control"/>.
        /// </summary>
        private void Click(Control control) {
            Size size = control.Bounds.Size;
            Point middle = control.TranslatePoint(new(size.Width / 2, size.Height / 2), Window)!.Value;
            Window.MouseDown(middle, MouseButton.Left);
            Window.MouseUp(middle, MouseButton.Left);
            Settle();
        }

        /// <summary>
        /// Runs the queued work of the user interface thread and lays the window out.
        /// </summary>
        private void Settle() {
            Dispatcher.UIThread.RunJobs();
            Window.UpdateLayout();
            Dispatcher.UIThread.RunJobs();
        }
    }
}