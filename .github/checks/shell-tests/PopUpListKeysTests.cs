using Avalonia.Controls;
using Avalonia.Headless.NUnit;
using Avalonia.Input;
using Avalonia.Interactivity;
using NUnit.Framework;
using PalworldRandomizer.Presentation.Elements;
using PalworldRandomizer.Presentation.ViewModels;

namespace ShellTests;

/// <summary>
/// Headless tests of the keys that work a pop-up list of the drawn window's tree of a test shell, pressed in the
/// window as a user presses them and handed by the window's input handler to the shell input.
/// </summary>
public sealed class PopUpListKeysTests {
    /// <summary>
    /// The width of the test window.
    /// </summary>
    private const double _windowWidth = 800;

    /// <summary>
    /// The height of the test window.
    /// </summary>
    private const double _windowHeight = 600;

    /// <summary>
    /// The index of the row that the keys move to in the language list.
    /// </summary>
    private const int _chosenRow = 1;

    /// <summary>
    /// Space on the focused language button opens the list with the focus on its first row. Down, Tab and Shift+Tab
    /// move the focus, and Enter on the focused row chooses its language, closes the list and gives the focus back to
    /// the button.
    /// </summary>
    [AvaloniaTest]
    public void KeysAloneChooseALanguage() {
        ShownWindow shown = Show();
        ButtonElement element = shown.Header.LanguageButton;
        Button button = shown.ButtonOf(element);
        button.Focus();
        Press(shown, Key.Space);
        List<Button> rows = RowsOf(shown, element);
        Assert.That(OpenStates(shown, element), Is.EqualTo((bool[])[true, true]));
        Assert.That(rows[0].IsFocused, Is.True);
        Press(shown, Key.Down);
        Press(shown, Key.Tab);
        Press(shown, Key.Tab, RawInputModifiers.Shift);
        Assert.That(rows[_chosenRow].IsFocused, Is.True);
        Press(shown, Key.Enter);
        Assert.That(OpenStates(shown, element), Is.EqualTo((bool[])[false, false]));
        Assert.That(shown.Shell.LanguageSelector.CurrentChoice.Code,
            Is.EqualTo(shown.Shell.LanguageSelector.Rows[_chosenRow].Choice.Code));
        Assert.That(button.IsFocused, Is.True);
    }

    /// <summary>
    /// A click on the language button opens the list with the focus on its first row. Escape pressed there closes the
    /// list and gives the focus back to the button. A second Escape, with no list open, reaches the button untaken.
    /// </summary>
    [AvaloniaTest]
    public void EscapeClosesTheLanguageListAndGivesTheFocusBack() {
        ShownWindow shown = Show();
        ButtonElement element = shown.Header.LanguageButton;
        Button button = shown.ButtonOf(element);
        shown.Click(button);
        Assert.That(RowsOf(shown, element)[0].IsFocused, Is.True);
        Press(shown, Key.Escape);
        Assert.That(OpenStates(shown, element), Is.EqualTo((bool[])[false, false]));
        Assert.That(button.IsFocused, Is.True);
        List<bool> takenOnArrival = [];
        button.AddHandler(InputElement.KeyDownEvent, (_, press) => takenOnArrival.Add(press.Handled),
            RoutingStrategies.Tunnel, handledEventsToo: true);
        Press(shown, Key.Escape);
        Assert.That(takenOnArrival, Is.EqualTo((bool[])[false]));
    }

    /// <summary>
    /// A right-click on the back button opens its list with the focus on the first row, Down moves the focus to the
    /// next row, and Escape closes the list and gives the focus back to the back button.
    /// </summary>
    [AvaloniaTest]
    public void KeysWorkTheBackButtonList() {
        ShownWindow shown = Show();
        INavigationHistory history = shown.Shell.SelectedTab.Page.History;
        history.Add(new HistoryEntry("Second"));
        history.Add(new HistoryEntry("Third"));
        shown.Settle();
        var element = (ButtonElement)shown.HistoryButtons.Children[0];
        Button button = shown.ButtonOf(element);
        shown.Click(button, MouseButton.Right);
        List<Button> rows = RowsOf(shown, element);
        Assert.That(OpenStates(shown, element), Is.EqualTo((bool[])[true, true]));
        Assert.That(rows[0].IsFocused, Is.True);
        Press(shown, Key.Down);
        Assert.That(rows[1].IsFocused, Is.True);
        Press(shown, Key.Escape);
        Assert.That(OpenStates(shown, element), Is.EqualTo((bool[])[false, false]));
        Assert.That(button.IsFocused, Is.True);
    }

    /// <summary>
    /// Shows the drawn tree of a new English shell, whose selected tab shows a New Tab page, in a test window.
    /// </summary>
    private static ShownWindow Show() => ShownWindow.Alone(
        TestShell.Create(ShellTestData.English(), ShellTestData.Version, BuildKind.Desktop), _windowWidth,
        _windowHeight);

    /// <summary>
    /// Presses and releases <paramref name="key"/> with <paramref name="modifiers"/> in the window of
    /// <paramref name="shown"/>.
    /// </summary>
    private static void Press(ShownWindow shown, Key key, RawInputModifiers modifiers = RawInputModifiers.None) =>
        TestInput.Press(shown.Window, key, modifiers);

    /// <summary>
    /// The drawn row buttons of the list of <paramref name="element"/>, in order.
    /// </summary>
    private static List<Button> RowsOf(ShownWindow shown, ButtonElement element) =>
        [.. element.PopUp!.Items.Select(shown.RowOf)];

    /// <summary>
    /// Whether the drawn pop-up of the list of <paramref name="element"/> is open, and whether the list is shown.
    /// </summary>
    private static bool[] OpenStates(ShownWindow shown, ButtonElement element) =>
        [shown.PopUpOf(element).IsOpen, element.PopUp!.IsShown];
}