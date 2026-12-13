using Avalonia;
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
    /// Defines the <see cref="WindowControls"/> property.
    /// </summary>
    public static readonly StyledProperty<object?> WindowControlsProperty =
        AvaloniaProperty.Register<MainView, object?>(nameof(WindowControls));

    /// <summary>
    /// Defines the <see cref="WindowButtonsRoom"/> property.
    /// </summary>
    public static readonly StyledProperty<Thickness> WindowButtonsRoomProperty =
        AvaloniaProperty.Register<MainView, Thickness>(nameof(WindowButtonsRoom));

    /// <summary>
    /// Loads the markup in <c>MainView.axaml</c>.
    /// </summary>
    public MainView() => InitializeComponent();

    /// <summary>
    /// The content that only the desktop window gives, shown at the right end of the top row. None in the browser.
    /// </summary>
    public object? WindowControls {
        get => GetValue(WindowControlsProperty);
        set => SetValue(WindowControlsProperty, value);
    }

    /// <summary>
    /// The room to keep free for the window buttons: its left and right sides at the two ends of the top row. None in
    /// the browser.
    /// </summary>
    public Thickness WindowButtonsRoom {
        get => GetValue(WindowButtonsRoomProperty);
        set => SetValue(WindowButtonsRoomProperty, value);
    }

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