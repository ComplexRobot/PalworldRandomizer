using Avalonia;
using Avalonia.Controls.Notifications;
using Avalonia.Headless.NUnit;
using Avalonia.Threading;
using Avalonia.VisualTree;
using NUnit.Framework;
using PalworldRandomizer;
using PalworldRandomizer.Notifications;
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
    /// The time a minor toast of the test would stay open.
    /// </summary>
    private static readonly TimeSpan MinorToastLifetime = TimeSpan.FromSeconds(5);

    /// <summary>
    /// The app runs with no lifetime, and a toast shown through <see cref="MainView.Show"/> lands in the toast host
    /// of a main view shown in a test window.
    /// </summary>
    [AvaloniaTest]
    public void ToastLandsInTheToastHost() {
        Assert.That(Application.Current, Is.TypeOf<App>());
        Assert.That(Application.Current!.ApplicationLifetime, Is.Null);
        MainView view = new();
        TestWindows.Show(view, WindowWidth, WindowHeight);
        Toasts toasts = new(MinorToastLifetime);
        view.Show(toasts);
        ToastMessage toast = new("Title", "Text", true);
        toasts.Show(toast);
        Dispatcher.UIThread.RunJobs();
        WindowNotificationManager host = view.GetVisualDescendants().OfType<WindowNotificationManager>().Single();
        Assert.That(host.Name, Is.EqualTo("ToastHost"));
        Assert.That(host.GetVisualDescendants().OfType<NotificationCard>().Select(card => card.Content),
            Is.EqualTo((object[])[toast]));
    }
}