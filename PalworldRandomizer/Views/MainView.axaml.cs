using Avalonia.Controls;
using Avalonia.Controls.Notifications;
using Avalonia.Input;
using Avalonia.Threading;
using PalworldRandomizer.Notifications;

namespace PalworldRandomizer.Views;

/// <summary>
/// The main view of the <see cref="App"/>.
/// </summary>
public partial class MainView : UserControl {
    /// <summary>
    /// Loads the markup in <c>MainView.axaml</c>.
    /// </summary>
    public MainView() => InitializeComponent();

    /// <summary>
    /// Shows each toast that <paramref name="toasts"/> raises and closes each one whose time is up.
    /// </summary>
    public void Show(IToasts toasts) {
        toasts.Shown += (_, toast) => Dispatcher.UIThread.Post(
            () => ToastHost.Show(toast, NotificationType.Information, TimeSpan.Zero));
        toasts.Expired += (_, toast) => Dispatcher.UIThread.Post(() => ToastHost.Close(toast));
    }

    /// <summary>
    /// Keeps a click on a toast's body from closing it, so that only its X closes it.
    /// </summary>
    private void OnToastBodyPressed(object? sender, PointerPressedEventArgs pressed) => pressed.Handled = true;
}