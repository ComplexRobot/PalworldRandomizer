using Avalonia;
using Avalonia.Controls;
using Avalonia.Headless.NUnit;
using Avalonia.Input;
using Avalonia.VisualTree;
using NUnit.Framework;
using PalworldRandomizer.Notifications;
using PalworldRandomizer.Presentation.ToastDisplay;
using PalworldRandomizer.Views;

namespace ShellTests;

/// <summary>
/// Tests of the toast host in the main view, in the real app started with no application lifetime.
/// </summary>
public sealed class ToastHostTests {
    /// <summary>
    /// The width of the test window.
    /// </summary>
    private const double WindowWidth = 800;

    /// <summary>
    /// The height of the test window.
    /// </summary>
    private const double WindowHeight = 450;

    /// <summary>
    /// The app runs with no lifetime, and a toast of the list that <see cref="MainView.Show"/> takes is drawn in the
    /// toast host of a main view shown in a test window.
    /// </summary>
    [AvaloniaTest]
    public void ToastLandsInTheToastHost() {
        Assert.That(Application.Current, Is.TypeOf<App>());
        Assert.That(Application.Current!.ApplicationLifetime, Is.Null);
        var shown = ShownToasts.Show();
        Toast toast = new("Title", "Text", true);
        shown.Toasts.Show(toast);
        TestInput.Settle(shown.Window);
        Assert.That(shown.Drawn(), Is.EqualTo((object[])[toast]));
    }

    /// <summary>
    /// A click on a toast's X closes that toast in the list, and the toast host stops drawing it.
    /// </summary>
    [AvaloniaTest]
    public void TheXClosesItsToast() {
        var shown = ShownToasts.Show();
        Toast first = new("First", "Text", true);
        Toast second = new("Second", "Text", true);
        shown.Toasts.Show(first);
        shown.Toasts.Show(second);
        TestInput.Settle(shown.Window);
        Control firstCard = shown.Host.GetRealizedContainers().First();
        TestInput.Click(firstCard.GetVisualDescendants().OfType<Button>().Single(), MouseButton.Left);
        Assert.That(shown.Toasts.Toasts, Is.EqualTo((Toast[])[second]));
        Assert.That(shown.Drawn(), Is.EqualTo((object[])[second]));
    }

    /// <summary>
    /// A main view in a test window, drawing a toast list of its own.
    /// </summary>
    /// <param name="Window">The test window.</param>
    /// <param name="Host">The toast host of the main view.</param>
    /// <param name="Toasts">The toast list that the main view draws.</param>
    private sealed record ShownToasts(Window Window, ItemsControl Host, ToastList Toasts) {
        /// <summary>
        /// Shows a new main view in a test window and hands it a new toast list.
        /// </summary>
        public static ShownToasts Show() {
            MainView view = new();
            Window window = TestWindows.Show(view, WindowWidth, WindowHeight);
            ToastList toasts = new(new Notifier());
            view.Show(toasts);
            return new(window, view.FindControl<ItemsControl>("ToastHost")!, toasts);
        }

        /// <summary>
        /// The toasts that the toast host draws, from the top.
        /// </summary>
        public IEnumerable<object?> Drawn() => Host.GetRealizedContainers().Select(container => container.DataContext);
    }
}