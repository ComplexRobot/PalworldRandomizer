using System.Windows;
using System.Windows.Controls;
using System.Windows.Controls.Primitives;
using System.Windows.Data;
using System.Windows.Input;
using System.Windows.Media;
using System.Windows.Shell;
using PalworldRandomizer.Presentation.Symbols;

namespace PalworldRandomizer.Wpf;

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
    public const double TotalWidth = _moveHandleWidth + _shownButtonCount * _buttonWidth;

    /// <summary>
    /// The width of the move handle.
    /// </summary>
    private const double _moveHandleWidth = 40;

    /// <summary>
    /// The number of buttons shown at a time: minimize, maximize or restore, and close.
    /// </summary>
    private const int _shownButtonCount = 3;

    /// <summary>
    /// The font size of the move handle's symbol.
    /// </summary>
    private const double _moveHandleSymbolSize = 16;

    /// <summary>
    /// The width of each button, as Windows draws its caption buttons.
    /// </summary>
    private const double _buttonWidth = 46;

    /// <summary>
    /// The fonts of the buttons' symbols: the Windows 11 symbol font, and the Windows 10 one where it is missing.
    /// </summary>
    private const string _buttonSymbolFonts = "Segoe Fluent Icons, Segoe MDL2 Assets";

    /// <summary>
    /// The font size of the buttons' symbols, as Windows draws them on its caption buttons.
    /// </summary>
    private const double _buttonSymbolSize = 10;

    /// <summary>
    /// The symbol of the minimize button in <see cref="_buttonSymbolFonts"/>.
    /// </summary>
    private const string _minimizeSymbol = "\uE921";

    /// <summary>
    /// The symbol of the maximize button in <see cref="_buttonSymbolFonts"/>.
    /// </summary>
    private const string _maximizeSymbol = "\uE922";

    /// <summary>
    /// The symbol of the restore button in <see cref="_buttonSymbolFonts"/>.
    /// </summary>
    private const string _restoreSymbol = "\uE923";

    /// <summary>
    /// The symbol of the close button in <see cref="_buttonSymbolFonts"/>.
    /// </summary>
    private const string _closeSymbol = "\uE8BB";

    /// <summary>
    /// The resource of the color of the buttons' symbols.
    /// </summary>
    private const string _symbolForegroundKey = "TextFillColorPrimaryBrush";

    /// <summary>
    /// The resource of the background of a button under the pointer.
    /// </summary>
    private const string _hoveredBackgroundKey = "SubtleFillColorSecondaryBrush";

    /// <summary>
    /// The resource of the background of a pressed button.
    /// </summary>
    private const string _pressedBackgroundKey = "SubtleFillColorTertiaryBrush";

    /// <summary>
    /// The background of the close button under the pointer, the red of the Windows close button.
    /// </summary>
    private static readonly SolidColorBrush _closeHoveredBackground = new(Color.FromRgb(0xC4, 0x2B, 0x1C));

    /// <summary>
    /// The look of a button: its symbol in the middle of a flat area, lit while the pointer is over it and more while
    /// it is pressed.
    /// </summary>
    private static readonly Style _buttonStyle = new(typeof(Button)) {
        Setters = {
            new Setter(WidthProperty, _buttonWidth),
            new Setter(FocusableProperty, false),
            new Setter(Control.BackgroundProperty, Brushes.Transparent),
            new Setter(Control.ForegroundProperty, new DynamicResourceExtension(_symbolForegroundKey)),
            new Setter(Control.FontFamilyProperty, new FontFamily(_buttonSymbolFonts)),
            new Setter(Control.FontSizeProperty, _buttonSymbolSize),
            new Setter(Control.TemplateProperty, ButtonTemplate()),
        },
        Triggers = {
            BackgroundTrigger(IsMouseOverProperty, new DynamicResourceExtension(_hoveredBackgroundKey)),
            BackgroundTrigger(ButtonBase.IsPressedProperty, new DynamicResourceExtension(_pressedBackgroundKey)),
        },
    };

    /// <summary>
    /// The look of the close button: that of <see cref="_buttonStyle"/>, red with a white symbol while the pointer is
    /// over it.
    /// </summary>
    private static readonly Style _closeButtonStyle = new(typeof(Button), _buttonStyle) {
        Triggers = {
            new Trigger {
                Property = IsMouseOverProperty,
                Value = true,
                Setters = {
                    new Setter(Control.BackgroundProperty, _closeHoveredBackground),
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
        Children.Add(CommandButton(_minimizeSymbol, _buttonStyle, SystemCommands.MinimizeWindow));
        Children.Add(CommandButton(_maximizeSymbol, StateStyle(Visibility.Visible, Visibility.Collapsed),
            SystemCommands.MaximizeWindow));
        Children.Add(CommandButton(_restoreSymbol, StateStyle(Visibility.Collapsed, Visibility.Visible),
            SystemCommands.RestoreWindow));
        Children.Add(CommandButton(_closeSymbol, _closeButtonStyle, SystemCommands.CloseWindow));
    }

    /// <summary>
    /// The move symbol in the middle of a slot as high as the controls, which takes input in the title area over its
    /// whole area. A press of the left mouse button on it moves the window that holds it until the button goes up, so
    /// a second press moves the window again and does not maximize it.
    /// </summary>
    private Border MoveHandle() {
        Border handle = new() {
            Width = _moveHandleWidth,
            Background = Brushes.Transparent,
            Cursor = Cursors.SizeAll,
            Child = new TextBlock {
                Text = new SymbolCharacters().ArrowMove,
                FontSize = _moveHandleSymbolSize,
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
    /// The look of <see cref="_buttonStyle"/>, shown as <paramref name="normal"/> while the window that holds the
    /// button is not maximized and as <paramref name="maximized"/> while it is.
    /// </summary>
    private static Style StateStyle(Visibility normal, Visibility maximized) => new(typeof(Button), _buttonStyle) {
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