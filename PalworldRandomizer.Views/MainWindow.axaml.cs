using Avalonia;
using Avalonia.Controls;
using Avalonia.Input;
using PalworldRandomizer.Presentation.Strip;

namespace PalworldRandomizer.Views;

/// <summary>
/// The main <see cref="Window"/> of the <see cref="App"/> on desktop. Its content reaches up into the title bar, it
/// gives the <see cref="MainView"/> it holds a move handle and the room to keep free for the window buttons, and it
/// tells the tab strip whether it is maximized and maximizes or makes itself normal when the strip sets it.
/// </summary>
public partial class MainWindow : Window, IMaximizableWindow {
    /// <summary>
    /// The width of the minimize, maximize and close buttons that Avalonia's Fluent theme draws: 45 each, with 2
    /// between them.
    /// </summary>
    private const double DrawnButtonsWidth = 3 * 45 + 2 * 2;

    /// <summary>
    /// The width kept free at the left on macOS, where the system draws its three buttons over the content.
    /// </summary>
    private const double MacOSButtonsWidth = 80;

    /// <summary>
    /// Loads the markup in <c>MainWindow.axaml</c>.
    /// </summary>
    public MainWindow() => InitializeComponent();

    /// <inheritdoc/>
    bool IMaximizableWindow.IsMaximized {
        get => WindowState == WindowState.Maximized;
        set => WindowState = value ? WindowState.Maximized : WindowState.Normal;
    }

    /// <summary>
    /// Gives a <see cref="MainView"/> that becomes the content a move handle and the room for the window buttons, and
    /// moves the content in by the frame that Avalonia draws whenever the decoration margin changes.
    /// </summary>
    protected override void OnPropertyChanged(AvaloniaPropertyChangedEventArgs change) {
        base.OnPropertyChanged(change);

        if (change.Property == ContentProperty && change.NewValue is MainView view) {
            WindowMoveHandle handle = new() { Height = ExtendClientAreaTitleBarHeightHint };
            handle.PointerPressed += OnHandlePressed;
            view.WindowControls = handle;
            view.WindowButtonsRoom = OperatingSystem.IsMacOS()
                ? new(MacOSButtonsWidth, 0, 0, 0)
                : new(0, 0, DrawnButtonsWidth, 0);
        } else if (change.Property == WindowDecorationMarginProperty) {
            Padding = FrameMargin();
        }
    }

    /// <summary>
    /// The part of the decoration margin that the frame and its shadow take, without the title bar. It is more than
    /// zero only where Avalonia draws the frame, on X11 while the window is not maximized.
    /// </summary>
    private Thickness FrameMargin() => new(
        WindowDecorationMargin.Left,
        Math.Max(0, WindowDecorationMargin.Top - ExtendClientAreaTitleBarHeightHint),
        WindowDecorationMargin.Right,
        WindowDecorationMargin.Bottom);

    /// <summary>
    /// Moves the window while the left mouse button drags the move handle.
    /// </summary>
    private void OnHandlePressed(object? sender, PointerPressedEventArgs pressed) {
        if (pressed.GetCurrentPoint(this).Properties.IsLeftButtonPressed) {
            BeginMoveDrag(pressed);
            pressed.Handled = true;
        }
    }
}