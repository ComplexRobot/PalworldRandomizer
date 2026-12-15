using Avalonia;
using Avalonia.Controls;
using Avalonia.Interactivity;
using Avalonia.Threading;
using PalworldRandomizer.Presentation.Input;
using PalworldRandomizer.Presentation.ToastDisplay;
using PalworldRandomizer.Presentation.ViewModels;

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
    /// The content that only the desktop window gives, shown at the right end of the tab strip's first row. None in
    /// the browser.
    /// </summary>
    public object? WindowControls {
        get => GetValue(WindowControlsProperty);
        set => SetValue(WindowControlsProperty, value);
    }

    /// <summary>
    /// The room to keep free for the window buttons: its left and right sides at the two ends of the tab strip's first
    /// row. None in the browser.
    /// </summary>
    public Thickness WindowButtonsRoom {
        get => GetValue(WindowButtonsRoomProperty);
        set => SetValue(WindowButtonsRoomProperty, value);
    }

    /// <summary>
    /// The handler that hands the keys and mouse buttons to the shell input of the first shell that becomes the data
    /// context.
    /// </summary>
    private ShellInputHandler? InputHandler { get; set; }

    /// <summary>
    /// The toasts that the toast host draws, which a toast's X asks to close that toast. None before
    /// <see cref="Show"/>.
    /// </summary>
    private IToastList? ShownToasts { get; set; }

    /// <summary>
    /// Draws the toasts of <paramref name="toasts"/> in the toast host, and draws them again each time they change.
    /// </summary>
    public void Show(IToastList toasts) {
        ShownToasts = toasts;
        DrawToasts();
        toasts.Changed += (_, _) => Dispatcher.UIThread.Post(DrawToasts);
    }

    /// <summary>
    /// Puts the toasts of <see cref="ShownToasts"/> into the toast host, oldest first.
    /// </summary>
    private void DrawToasts() => ToastHost.ItemsSource = ShownToasts!.Toasts;

    /// <summary>
    /// Asks <see cref="ShownToasts"/> to close the toast whose X was clicked.
    /// </summary>
    private void OnToastCloseClick(object? sender, RoutedEventArgs click) =>
        ShownToasts!.Close((Toast)((Control)sender!).DataContext!);

    /// <summary>
    /// Takes the shell's keys and mouse buttons for the first shell that becomes the data context.
    /// </summary>
    protected override void OnDataContextChanged(EventArgs change) {
        base.OnDataContextChanged(change);

        if (InputHandler == null && DataContext is IShellViewModel shell) {
            InputHandler = new(this, new ShellInput(shell));
        }
    }
}