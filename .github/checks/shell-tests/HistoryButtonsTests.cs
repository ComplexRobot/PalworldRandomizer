using Avalonia;
using Avalonia.Controls;
using Avalonia.Controls.Primitives;
using Avalonia.Headless.NUnit;
using Avalonia.Input;
using NUnit.Framework;
using PalworldRandomizer.Presentation.Elements;
using PalworldRandomizer.Presentation.ViewModels;

namespace ShellTests;

/// <summary>
/// Headless tests of the drawn back and forward buttons in the drawn window's tree of a test shell, which move in the
/// history of the selected tab's page.
/// </summary>
public sealed class HistoryButtonsTests {
    /// <summary>
    /// The width of the test window.
    /// </summary>
    private const double WindowWidth = 800;

    /// <summary>
    /// The height of the test window.
    /// </summary>
    private const double WindowHeight = 600;

    /// <summary>
    /// The second entry of a history.
    /// </summary>
    private readonly HistoryEntry second = new("Second");

    /// <summary>
    /// The third entry of a history.
    /// </summary>
    private readonly HistoryEntry third = new("Third");

    /// <summary>
    /// A history with one entry shows neither button.
    /// </summary>
    [AvaloniaTest]
    public void ButtonsAreAbsentWithOneEntry() {
        ShownButtons shown = new();
        Assert.That(shown.BackButton.IsEffectivelyVisible, Is.False);
        Assert.That(shown.ForwardButton.IsEffectivelyVisible, Is.False);
    }

    /// <summary>
    /// A history with two entries shows both buttons, each enabled only when an entry lies its way.
    /// </summary>
    [AvaloniaTest]
    public void ButtonsShowWithTwoEntries() {
        ShownButtons shown = new();
        shown.Add(second);
        Assert.That(shown.BackButton.IsEffectivelyVisible, Is.True);
        Assert.That(shown.ForwardButton.IsEffectivelyVisible, Is.True);
        Assert.That(shown.BackButton.IsEffectivelyEnabled, Is.True);
        Assert.That(shown.ForwardButton.IsEffectivelyEnabled, Is.False);
    }

    /// <summary>
    /// A click on back and then on forward moves the current entry back and forward.
    /// </summary>
    [AvaloniaTest]
    public void ClicksMoveTheCurrentEntry() {
        ShownButtons shown = new();
        HistoryEntry first = shown.History.Current;
        shown.Add(second);
        shown.Shown.Click(shown.BackButton);
        Assert.That(shown.History.Current, Is.SameAs(first));
        Assert.That(shown.BackButton.IsEffectivelyEnabled, Is.False);
        Assert.That(shown.ForwardButton.IsEffectivelyEnabled, Is.True);
        shown.Shown.Click(shown.ForwardButton);
        Assert.That(shown.History.Current, Is.SameAs(second));
    }

    /// <summary>
    /// A right-click on back lists the entries behind, nearest first, and on forward the entries ahead, each list
    /// under its button, and a click on an entry makes it current.
    /// </summary>
    [AvaloniaTest]
    public void ChoicesInTheRightClickListsMoveTheCurrentEntry() {
        ShownButtons shown = new();
        HistoryEntry first = shown.History.Current;
        shown.Add(second);
        shown.Add(third);
        List<Button> behind = shown.OpenList(shown.BackElement);
        Assert.That(shown.TextsOf(shown.BackElement), Is.EqualTo((string[])[second.Text, first.Text]));
        shown.Shown.Click(behind[1]);
        Assert.That(shown.History.Current, Is.SameAs(first));
        List<Button> ahead = shown.OpenList(shown.ForwardElement);
        Assert.That(shown.TextsOf(shown.ForwardElement), Is.EqualTo((string[])[second.Text, third.Text]));
        shown.Shown.Click(ahead[1]);
        Assert.That(shown.History.Current, Is.SameAs(third));
    }

    /// <summary>
    /// The history buttons of the drawn tree of a new English shell, whose selected tab shows a New Tab page.
    /// </summary>
    private sealed class ShownButtons {
        /// <summary>
        /// Shows the drawn tree of a new English shell in a test window.
        /// </summary>
        public ShownButtons() => Shown = ShownWindow.Alone(
            TestShell.Create(ShellTestData.English(), ShellTestData.Version, BuildKind.Desktop), WindowWidth,
            WindowHeight);

        /// <summary>
        /// The shown tree.
        /// </summary>
        public ShownWindow Shown { get; }

        /// <summary>
        /// The history of the selected tab's page, which the buttons move in.
        /// </summary>
        public INavigationHistory History => Shown.Shell.SelectedTab.Page.History;

        /// <summary>
        /// The element of the back button.
        /// </summary>
        public ButtonElement BackElement => (ButtonElement)Shown.HistoryButtons.Children[0];

        /// <summary>
        /// The element of the forward button.
        /// </summary>
        public ButtonElement ForwardElement => (ButtonElement)Shown.HistoryButtons.Children[1];

        /// <summary>
        /// The drawn back button.
        /// </summary>
        public Button BackButton => Shown.ButtonOf(BackElement);

        /// <summary>
        /// The drawn forward button.
        /// </summary>
        public Button ForwardButton => Shown.ButtonOf(ForwardElement);

        /// <summary>
        /// Adds <paramref name="entry"/> to the history and lets the window settle.
        /// </summary>
        public void Add(HistoryEntry entry) {
            History.Add(entry);
            Shown.Settle();
        }

        /// <summary>
        /// Right-clicks the drawn button of <paramref name="element"/>, checks that its list opened under it, and
        /// returns the list's row buttons.
        /// </summary>
        public List<Button> OpenList(ButtonElement element) {
            Button button = Shown.ButtonOf(element);
            Shown.Click(button, MouseButton.Right);
            Popup popUp = Shown.Drawn<Panel>(element).Children.OfType<Popup>().Single();
            Assert.That(popUp.IsOpen, Is.True);
            List<Button> rows = [.. element.PopUp!.Items.Select(Shown.RowOf)];
            double buttonBottom = button.PointToScreen(new(0, button.Bounds.Height)).Y;
            Assert.That(rows[0].PointToScreen(new(0, 0)).Y, Is.GreaterThanOrEqualTo(buttonBottom));
            return rows;
        }

        /// <summary>
        /// The drawn texts of the rows of the list of <paramref name="element"/>, in order.
        /// </summary>
        public List<string?> TextsOf(ButtonElement element) =>
            [.. element.PopUp!.Items.Cast<TextElement>().Select(item => Shown.TextOf(item).Text)];
    }
}