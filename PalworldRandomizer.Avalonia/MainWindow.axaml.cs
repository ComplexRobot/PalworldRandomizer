using Avalonia;
using Avalonia.Controls;
using Avalonia.Input;
using Avalonia.Interactivity;
using Avalonia.Layout;
using PalworldRandomizer.Presentation.Strip;

namespace PalworldRandomizer.Avalonia;

/// <summary>
/// The main <see cref="Window"/> of the <see cref="App"/> on desktop. Its content reaches up into the title bar. It
/// shows the drawn content of the window's tree with a move handle beside the window buttons, gives the drawn strip the
/// room to keep free for both, and tells the strip whether it is maximized and maximizes or makes itself normal when
/// the strip sets it.
/// </summary>
public partial class MainWindow : Window, IMaximizableWindow, IWindowButtonsHost {
    /// <summary>
    /// The width of the minimize, maximize and close buttons that Avalonia's Fluent theme draws: 45 each, with 2
    /// between them.
    /// </summary>
    private const double _drawnButtonsWidth = 3 * 45 + 2 * 2;

    /// <summary>
    /// The width kept free at the left on macOS, where the system draws its three buttons over the content.
    /// </summary>
    private const double _macOSButtonsWidth = 80;

    /// <summary>
    /// The handle that moves the window, at the right end of the strip's first row inside the window buttons.
    /// </summary>
    private readonly WindowMoveHandle _handle;

    /// <summary>
    /// Loads the markup in <c>MainWindow.axaml</c> and makes the move handle one title bar high, right of the room
    /// for the window buttons.
    /// </summary>
    public MainWindow() {
        InitializeComponent();
        _handle = new() {
            Height = ExtendClientAreaTitleBarHeightHint,
            HorizontalAlignment = HorizontalAlignment.Right,
            VerticalAlignment = VerticalAlignment.Top,
            Margin = new(0, 0, SystemButtonsRoom().Right, 0),
        };
        _handle.PointerPressed += OnHandlePressed;
        AddHandler(PointerPressedEvent, (_, pressed) => Console.Error.WriteLine($"PROBE press route={pressed.Route} source={pressed.Source?.GetType().Name} handled={pressed.Handled} focus={FocusManager?.GetFocusedElement()?.GetType().Name}"), RoutingStrategies.Tunnel | RoutingStrategies.Bubble, true);
        AddHandler(PointerReleasedEvent, (_, released) => Console.Error.WriteLine($"PROBE release route={released.Route} source={released.Source?.GetType().Name} handled={released.Handled} focus={FocusManager?.GetFocusedElement()?.GetType().Name}"), RoutingStrategies.Tunnel | RoutingStrategies.Bubble, true);
        AddHandler(GotFocusEvent, (_, focused) => Console.Error.WriteLine($"PROBE got focus source={focused.Source?.GetType().Name}"), RoutingStrategies.Bubble, true);
        AddHandler(LostFocusEvent, (_, lost) => Console.Error.WriteLine($"PROBE lost focus source={lost.Source?.GetType().Name}"), RoutingStrategies.Bubble, true);
    }

    /// <inheritdoc/>
    bool IMaximizableWindow.IsMaximized {
        get => WindowState == WindowState.Maximized;
        set => WindowState = value ? WindowState.Maximized : WindowState.Normal;
    }

    /// <summary>
    /// The room for the buttons that the system or Avalonia draws, and at the right for the move handle as well.
    /// </summary>
    public Thickness WindowButtonsRoom =>
        new(SystemButtonsRoom().Left, 0, SystemButtonsRoom().Right + _handle.Width, 0);

    /// <summary>
    /// Shows <paramref name="content"/>, the drawn content of the window's tree, with the move handle over it.
    /// </summary>
    public void ShowContent(Control content) => Content = new Panel { Children = { content, _handle } };

    /// <summary>
    /// Moves the content in by the frame that Avalonia draws whenever the decoration margin changes.
    /// </summary>
    protected override void OnPropertyChanged(AvaloniaPropertyChangedEventArgs change) {
        base.OnPropertyChanged(change);

        if (change.Property == WindowDecorationMarginProperty) {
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
    /// The room for the buttons that the system or Avalonia draws: at the left on macOS, and at the right elsewhere.
    /// </summary>
    private static Thickness SystemButtonsRoom() => OperatingSystem.IsMacOS()
        ? new(_macOSButtonsWidth, 0, 0, 0)
        : new(0, 0, _drawnButtonsWidth, 0);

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