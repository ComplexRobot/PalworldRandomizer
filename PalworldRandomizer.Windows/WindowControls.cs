using System.Windows;
using System.Windows.Controls;
using System.Windows.Controls.Primitives;
using System.Windows.Data;
using System.Windows.Input;
using System.Windows.Media;
using System.Windows.Shell;
using PalworldRandomizer.Presentation.Symbols;

namespace PalworldRandomizer.Windows;

/// <summary>
/// The controls at the right end of the window's title area, <see cref="TotalWidth"/> wide: the move handle, then the
/// minimize, the maximize or restore, and the close button. Each takes input in the title area. The window that holds
/// the controls moves while the left mouse button drags the move handle. Each button sends that window the system
/// command it shows, in the look of the Windows caption buttons. The maximize button shows while that window is not
/// maximized, the restore button while it is. The buttons take the height of the controls, and the move handle takes
/// the font of the controls.
/// </summary>
internal sealed class WindowControls : StackPanel {
    /// <summary>
    /// The width of the move handle and the buttons shown together: the maximize and the restore button never show at
    /// the same time.
    /// </summary>
    public const double TotalWidth = MoveHandleWidth + ShownButtonCount * ButtonWidth;

    /// <summary>
    /// The width of the move handle.
    /// </summary>
    private const double MoveHandleWidth = 40;

    /// <summary>
    /// The number of buttons shown at a time: minimize, maximize or restore, and close.
    /// </summary>
    private const int ShownButtonCount = 3;

    /// <summary>
    /// The font size of the move handle's symbol.
    /// </summary>
    private const double MoveHandleSymbolSize = 16;

    /// <summary>
    /// The width of each button, as Windows draws its caption buttons.
    /// </summary>
    private const double ButtonWidth = 46;

    /// <summary>
    /// The fonts of the buttons' symbols: the Windows 11 symbol font, and the Windows 10 one where it is missing.
    /// </summary>
    private const string ButtonSymbolFonts = "Segoe Fluent Icons, Segoe MDL2 Assets";

    /// <summary>
    /// The font size of the buttons' symbols, as Windows draws them on its caption buttons.
    /// </summary>
    private const double ButtonSymbolSize = 10;

    /// <summary>
    /// The symbol of the minimize button in <see cref="ButtonSymbolFonts"/>.
    /// </summary>
    private const string MinimizeSymbol = "\uE921";

    /// <summary>
    /// The symbol of the maximize button in <see cref="ButtonSymbolFonts"/>.
    /// </summary>
    private const string MaximizeSymbol = "\uE922";

    /// <summary>
    /// The symbol of the restore button in <see cref="ButtonSymbolFonts"/>.
    /// </summary>
    private const string RestoreSymbol = "\uE923";

    /// <summary>
    /// The symbol of the close button in <see cref="ButtonSymbolFonts"/>.
    /// </summary>
    private const string CloseSymbol = "\uE8BB";

    /// <summary>
    /// The resource of the color of the buttons' symbols.
    /// </summary>
    private const string SymbolForegroundKey = "TextFillColorPrimaryBrush";

    /// <summary>
    /// The resource of the background of a button under the pointer.
    /// </summary>
    private const string HoveredBackgroundKey = "SubtleFillColorSecondaryBrush";

    /// <summary>
    /// The resource of the background of a pressed button.
    /// </summary>
    private const string PressedBackgroundKey = "SubtleFillColorTertiaryBrush";

    /// <summary>
    /// The background of the close button under the pointer, the red of the Windows close button.
    /// </summary>
    private static readonly SolidColorBrush CloseHoveredBackground = new(Color.FromRgb(0xC4, 0x2B, 0x1C));

    /// <summary>
    /// The look of a button: its symbol in the middle of a flat area, lit while the pointer is over it and more while
    /// it is pressed.
    /// </summary>
    private static readonly Style ButtonStyle = new(typeof(Button)) {
        Setters = {
            new Setter(WidthProperty, ButtonWidth),
            new Setter(FocusableProperty, false),
            new Setter(Control.BackgroundProperty, Brushes.Transparent),
            new Setter(Control.ForegroundProperty, new DynamicResourceExtension(SymbolForegroundKey)),
            new Setter(Control.FontFamilyProperty, new FontFamily(ButtonSymbolFonts)),
            new Setter(Control.FontSizeProperty, ButtonSymbolSize),
            new Setter(Control.TemplateProperty, ButtonTemplate()),
        },
        Triggers = {
            BackgroundTrigger(IsMouseOverProperty, new DynamicResourceExtension(HoveredBackgroundKey)),
            BackgroundTrigger(ButtonBase.IsPressedProperty, new DynamicResourceExtension(PressedBackgroundKey)),
        },
    };

    /// <summary>
    /// The look of the close button: that of <see cref="ButtonStyle"/>, red with a white symbol while the pointer is
    /// over it.
    /// </summary>
    private static readonly Style CloseButtonStyle = new(typeof(Button), ButtonStyle) {
        Triggers = {
            new Trigger {
                Property = IsMouseOverProperty,
                Value = true,
                Setters = {
                    new Setter(Control.BackgroundProperty, CloseHoveredBackground),
                    new Setter(Control.ForegroundProperty, Brushes.White),
                },
            },
        },
    };

    /// <summary>
    /// Puts the move handle and the buttons side by side at the top right of the space over the window's content.
    /// </summary>
    public WindowControls() {
        Width = TotalWidth;
        Orientation = Orientation.Horizontal;
        HorizontalAlignment = HorizontalAlignment.Right;
        VerticalAlignment = VerticalAlignment.Top;
        Children.Add(MoveHandle());
        Children.Add(CommandButton(MinimizeSymbol, ButtonStyle, SystemCommands.MinimizeWindow));
        Children.Add(CommandButton(MaximizeSymbol, StateStyle(Visibility.Visible, Visibility.Collapsed),
            SystemCommands.MaximizeWindow));
        Children.Add(CommandButton(RestoreSymbol, StateStyle(Visibility.Collapsed, Visibility.Visible),
            SystemCommands.RestoreWindow));
        Children.Add(CommandButton(CloseSymbol, CloseButtonStyle, SystemCommands.CloseWindow));
    }

    /// <summary>
    /// The move symbol in the middle of a slot as high as the controls, which takes input in the title area over its
    /// whole area. A press of the left mouse button on it moves the window that holds it until the button goes up, so
    /// a second press moves the window again and does not maximize it.
    /// </summary>
    private Border MoveHandle() {
        Border handle = new() {
            Width = MoveHandleWidth,
            Background = Brushes.Transparent,
            Cursor = Cursors.SizeAll,
            Child = new TextBlock {
                Text = new SymbolCharacters().ArrowMove,
                FontSize = MoveHandleSymbolSize,
                HorizontalAlignment = HorizontalAlignment.Center,
                VerticalAlignment = VerticalAlignment.Center,
            },
        };
        WindowChrome.SetIsHitTestVisibleInChrome(handle, true);
        handle.MouseLeftButtonDown += (_, press) => {
            press.Handled = true;
            Window.GetWindow(this)!.DragMove();
        };
        return handle;
    }

    /// <summary>
    /// A button with <paramref name="symbol"/> in <paramref name="style"/> that takes input in the title area and
    /// runs <paramref name="command"/> on the window that holds it when it is clicked.
    /// </summary>
    private Button CommandButton(string symbol, Style style, Action<Window> command) {
        Button button = new() { Content = symbol, Style = style };
        WindowChrome.SetIsHitTestVisibleInChrome(button, true);
        button.Click += (_, _) => command(Window.GetWindow(this)!);
        return button;
    }

    /// <summary>
    /// The look of <see cref="ButtonStyle"/>, shown as <paramref name="normal"/> while the window that holds the
    /// button is not maximized and as <paramref name="maximized"/> while it is.
    /// </summary>
    private static Style StateStyle(Visibility normal, Visibility maximized) => new(typeof(Button), ButtonStyle) {
        Setters = { new Setter(VisibilityProperty, normal) },
        Triggers = {
            new DataTrigger {
                Binding = new Binding(nameof(Window.WindowState)) {
                    RelativeSource = new(RelativeSourceMode.FindAncestor, typeof(Window), 1),
                },
                Value = WindowState.Maximized,
                Setters = { new Setter(VisibilityProperty, maximized) },
            },
        },
    };

    /// <summary>
    /// The template of a button: its content in the middle of a frame with the button's background.
    /// </summary>
    private static ControlTemplate ButtonTemplate() {
        FrameworkElementFactory content = new(typeof(ContentPresenter));
        content.SetValue(HorizontalAlignmentProperty, HorizontalAlignment.Center);
        content.SetValue(VerticalAlignmentProperty, VerticalAlignment.Center);
        FrameworkElementFactory frame = new(typeof(Border));
        frame.SetValue(Border.BackgroundProperty, new TemplateBindingExtension(Control.BackgroundProperty));
        frame.AppendChild(content);
        return new(typeof(Button)) { VisualTree = frame };
    }

    /// <summary>
    /// A trigger that gives a button <paramref name="background"/> while <paramref name="property"/> is true.
    /// </summary>
    private static Trigger BackgroundTrigger(DependencyProperty property, DynamicResourceExtension background) =>
        new() {
            Property = property,
            Value = true,
            Setters = { new Setter(Control.BackgroundProperty, background) },
        };
}