using Avalonia;
using Avalonia.Controls;
using Avalonia.Controls.Primitives;
using Avalonia.Headless.NUnit;
using Avalonia.Input;
using NUnit.Framework;
using PalworldRandomizer.Presentation.ViewModels;
using PalworldRandomizer.Views;

namespace ShellTests;

/// <summary>
/// Headless tests of the back and forward buttons' view alone, in a test window of the real app.
/// </summary>
public sealed class NavigationButtonsViewTests {
    /// <summary>
    /// The width of the test window.
    /// </summary>
    private const double WindowWidth = 400;

    /// <summary>
    /// The height of the test window.
    /// </summary>
    private const double WindowHeight = 300;

    /// <summary>
    /// The first entry of the history of each test.
    /// </summary>
    private readonly HistoryEntry first = new("First");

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
        ShownButtons shown = new(new NavigationHistory(first));
        Assert.That(shown.BackButton.IsEffectivelyVisible, Is.False);
        Assert.That(shown.ForwardButton.IsEffectivelyVisible, Is.False);
    }

    /// <summary>
    /// A history with two entries shows both buttons, each enabled only when an entry lies its way.
    /// </summary>
    [AvaloniaTest]
    public void ButtonsShowWithTwoEntries() {
        ShownButtons shown = new(new NavigationHistory(first));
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
        NavigationHistory history = new(first);
        ShownButtons shown = new(history);
        shown.Add(second);
        TestInput.Click(shown.BackButton, MouseButton.Left);
        Assert.That(history.Current, Is.SameAs(first));
        Assert.That(shown.BackButton.IsEffectivelyEnabled, Is.False);
        Assert.That(shown.ForwardButton.IsEffectivelyEnabled, Is.True);
        TestInput.Click(shown.ForwardButton, MouseButton.Left);
        Assert.That(history.Current, Is.SameAs(second));
    }

    /// <summary>
    /// A right-click on back lists the entries behind, nearest first, and on forward the entries ahead, each list
    /// under its button, and a click on an entry makes it current.
    /// </summary>
    [AvaloniaTest]
    public void ChoicesInTheRightClickListsMoveTheCurrentEntry() {
        NavigationHistory history = new(first);
        ShownButtons shown = new(history);
        shown.Add(second);
        shown.Add(third);
        List<MenuItem> behind = shown.OpenList(shown.BackButton);
        Assert.That(behind.Select(item => item.Header), Is.EqualTo((string[])[second.Text, first.Text]));
        TestInput.Click(behind[1], MouseButton.Left);
        Assert.That(history.Current, Is.SameAs(first));
        List<MenuItem> ahead = shown.OpenList(shown.ForwardButton);
        Assert.That(ahead.Select(item => item.Header), Is.EqualTo((string[])[second.Text, third.Text]));
        TestInput.Click(ahead[1], MouseButton.Left);
        Assert.That(history.Current, Is.SameAs(third));
    }

    /// <summary>
    /// The buttons of a history, shown in their view in a test window.
    /// </summary>
    private sealed class ShownButtons {
        /// <summary>
        /// Shows the buttons of <paramref name="history"/>.
        /// </summary>
        public ShownButtons(NavigationHistory history) {
            History = history;
            View = new() { DataContext = history };
            Window = TestWindows.Show(View, WindowWidth, WindowHeight);
            TestInput.Settle(Window);
        }

        /// <summary>
        /// The view of the buttons.
        /// </summary>
        private NavigationButtonsView View { get; }

        /// <summary>
        /// The back button.
        /// </summary>
        public Button BackButton => View.FindControl<Button>("BackButton")!;

        /// <summary>
        /// The forward button.
        /// </summary>
        public Button ForwardButton => View.FindControl<Button>("ForwardButton")!;

        /// <summary>
        /// The history the buttons move in.
        /// </summary>
        private NavigationHistory History { get; }

        /// <summary>
        /// The test window that holds the view.
        /// </summary>
        private Window Window { get; }

        /// <summary>
        /// Adds <paramref name="entry"/> to the history and lets the window settle.
        /// </summary>
        public void Add(HistoryEntry entry) {
            History.Add(entry);
            TestInput.Settle(Window);
        }

        /// <summary>
        /// Right-clicks <paramref name="button"/>, checks that its list opened under it, and returns the list's items.
        /// </summary>
        public List<MenuItem> OpenList(Button button) {
            TestInput.Click(button, MouseButton.Right);
            var list = (MenuFlyout)FlyoutBase.GetAttachedFlyout(button)!;
            Assert.That(list.IsOpen, Is.True);
            List<MenuItem> items = [.. list.Items.OfType<MenuItem>()];
            Control listTop = items[0];
            double buttonBottom = button.PointToScreen(new(0, button.Bounds.Height)).Y;
            Assert.That(listTop.PointToScreen(new(0, 0)).Y, Is.GreaterThanOrEqualTo(buttonBottom));
            return items;
        }
    }
}