using Avalonia.Controls;
using Avalonia.Controls.Primitives;
using Avalonia.Headless.NUnit;
using Avalonia.Layout;
using Avalonia.Media.Imaging;
using Avalonia.Platform;
using Avalonia.VisualTree;
using NUnit.Framework;
using PalworldRandomizer.Presentation.Elements;
using PalworldRandomizer.Presentation.ViewModels;

namespace ShellTests;

/// <summary>
/// Headless tests of the drawn language button and its list in the drawn window's tree of a test shell.
/// </summary>
public sealed class LanguageButtonTests {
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
    /// The button shows the flag of the current language and a chevron, and its list is closed before a click.
    /// </summary>
    [AvaloniaTest]
    public void ButtonDrawsAFlagAndAChevron() {
        var selector = Selector.Show(RoomyHeight);
        Image flag = selector.ButtonFlag();
        Assert.That(flag.Bounds.Width, Is.GreaterThan(0));
        Assert.That(Pixels(flag), Is.EqualTo(FlagPixels(selector.ViewModel.CurrentChoice.CountryCode)));
        TextBlock chevron = selector.Button.GetVisualDescendants().OfType<TextBlock>().Single();
        Assert.That(chevron.Text, Is.EqualTo(selector.Shown.Symbols.ChevronDown));
        Assert.That(chevron.Bounds.Width, Is.GreaterThan(0));
        Assert.That(selector.ListIsOpen(), Is.False);
    }

    /// <summary>
    /// A click on the button opens the list with one row per language, each with its flag and its name.
    /// </summary>
    [AvaloniaTest]
    public void ListShowsEveryLanguageWithItsFlag() {
        var selector = Selector.Show(RoomyHeight);
        selector.OpenList();
        List<Button> rows = selector.Rows();
        Assert.That(rows, Has.Count.EqualTo(selector.ViewModel.Rows.Count));
        rows.Zip(selector.ViewModel.Rows).ToList().ForEach(pair => {
            Assert.That(Pixels(pair.First.GetVisualDescendants().OfType<Image>().Single()),
                Is.EqualTo(FlagPixels(pair.Second.CountryCode)));
            Assert.That(pair.First.GetVisualDescendants().OfType<TextBlock>().Select(text => text.Text),
                Does.Contain(pair.Second.Name));
        });
    }

    /// <summary>
    /// One row has a check mark, the current one, and the mark moves to the row that a click chooses, which closes
    /// the list.
    /// </summary>
    [AvaloniaTest]
    public void CheckMarkMovesWithAChoice() {
        var selector = Selector.Show(RoomyHeight);
        selector.OpenList();
        Assert.That(selector.CheckedCodes(), Is.EqualTo((string[])[selector.ViewModel.CurrentChoice.Code]));
        selector.Choose(German);
        Assert.That(selector.ListIsOpen(), Is.False);
        selector.OpenList();
        Assert.That(selector.CheckedCodes(), Is.EqualTo((string[])[German]));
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
        using Bitmap flag = new(AssetLoader.Open(ShellTestData.FlagAddress(countryCode)));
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
    /// The drawn language button of a new English shell, shown in a test window, with the shell's language selector.
    /// </summary>
    /// <param name="height">The height of the test window.</param>
    private sealed class Selector(double height) {
        /// <summary>
        /// The drawn tree of a new English shell, shown in a test window of the height the selector was made with.
        /// </summary>
        public ShownWindow Shown { get; } = ShownWindow.Alone(
            TestShell.Create(ShellTestData.English(), ShellTestData.Version, BuildKind.Desktop), WindowWidth, height);

        /// <summary>
        /// The language selector that the button shows.
        /// </summary>
        public ILanguageSelectorViewModel ViewModel => Shown.Shell.LanguageSelector;

        /// <summary>
        /// The drawn button that opens the list.
        /// </summary>
        public Button Button => Shown.ButtonOf(Element);

        /// <summary>
        /// The element of the language button.
        /// </summary>
        private ButtonElement Element => Shown.Header.LanguageButton;

        /// <summary>
        /// The element of the list.
        /// </summary>
        private PopUpListElement List => Element.PopUp!;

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
        public void OpenList() => Shown.Click(Button);

        /// <summary>
        /// True while the pop-up of the list is open.
        /// </summary>
        public bool ListIsOpen() => Shown.Drawn<Panel>(Element).Children.OfType<Popup>().Single().IsOpen;

        /// <summary>
        /// The row buttons of the open list, in order.
        /// </summary>
        public List<Button> Rows() => [.. List.Items.Select(Shown.RowOf)];

        /// <summary>
        /// Clicks the row of the language of <paramref name="code"/>.
        /// </summary>
        public void Choose(string code) =>
            Shown.Click(Rows()[ViewModel.Rows.Select(row => row.Choice.Code).ToList().IndexOf(code)]);

        /// <summary>
        /// The codes of the languages of the rows that show their check mark.
        /// </summary>
        public List<string> CheckedCodes() => [.. Rows().Zip(ViewModel.Rows)
            .Where(pair => pair.First.GetVisualDescendants().OfType<TextBlock>()
                .Any(mark => mark.Text == Shown.Symbols.Checkmark && mark.Opacity > 0))
            .Select(pair => pair.Second.Choice.Code)];

        /// <summary>
        /// The vertical scroll bar of the scroll viewer that holds the rows of the open list.
        /// </summary>
        public ScrollBar ListScrollBar() => Rows()[0].FindAncestorOfType<ScrollViewer>()!.GetVisualDescendants()
            .OfType<ScrollBar>()
            .Single(bar => bar.Orientation == Orientation.Vertical);
    }
}