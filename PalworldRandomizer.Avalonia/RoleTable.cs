using Avalonia;
using Avalonia.Controls;
using Avalonia.Layout;
using Avalonia.Media;
using PalworldRandomizer.Presentation.Elements;

namespace PalworldRandomizer.Avalonia;

/// <summary>
/// The look of each role of the containers, texts, symbols and pictures that <see cref="FrameworkDrawing"/> draws, as
/// the Avalonia views give the same parts. Colors are the theme's resources, so they follow the theme. A role that a
/// kind has no look for leaves the kind's standard look.
/// </summary>
internal static class RoleTable {
    /// <summary>
    /// The font size of small text.
    /// </summary>
    private const double _smallTextSize = 12;

    /// <summary>
    /// The font size of a symbol at the size of the text.
    /// </summary>
    private const double _symbolSize = 16;

    /// <summary>
    /// The width of the slot of a <see cref="ElementRole.Mark"/>.
    /// </summary>
    private const double _markWidth = 20;

    /// <summary>
    /// The width that a <see cref="ElementRole.PageColumn"/> takes at most.
    /// </summary>
    private const double _pageColumnWidth = 720;

    /// <summary>
    /// The margin around a page column and a page title.
    /// </summary>
    private const double _pageMargin = 32;

    /// <summary>
    /// The theme's brush of dimmed text.
    /// </summary>
    private const string _dimmedTextBrush = "SystemControlForegroundBaseMediumBrush";

    /// <summary>
    /// The theme's brush of lines and of the background of a badge.
    /// </summary>
    private const string _lineBrush = "SystemControlBackgroundBaseLowBrush";

    /// <summary>
    /// The theme's brush of the background of the status bar and of a toast.
    /// </summary>
    private const string _chromeBrush = "SystemControlBackgroundChromeMediumLowBrush";

    /// <summary>
    /// Gives the frame of a container the look of <paramref name="role"/>.
    /// </summary>
    public static void StyleContainer(ElementRole role, Border frame) {
        switch (role) {
            case ElementRole.Toolbar:
                frame.Padding = new(8, 4);
                break;
            case ElementRole.TitleRow:
                frame.Padding = new(12, 6);
                frame.BorderThickness = new(0, 0, 0, 1);
                UseBrush(frame, Border.BorderBrushProperty, _lineBrush);
                break;
            case ElementRole.PageColumn:
                frame.MaxWidth = _pageColumnWidth;
                frame.Margin = new(_pageMargin);
                break;
            case ElementRole.StatusBar:
                frame.Height = 24;
                UseBrush(frame, Border.BackgroundProperty, _chromeBrush);
                break;
            case ElementRole.ToastStack:
                frame.HorizontalAlignment = HorizontalAlignment.Right;
                frame.VerticalAlignment = VerticalAlignment.Top;
                frame.Margin = new(0, 8, 8, 0);
                break;
            case ElementRole.Toast:
                frame.Width = 350;
                frame.BorderThickness = new(1);
                frame.CornerRadius = new(4);
                frame.Padding = new(12, 8, 8, 12);
                UseBrush(frame, Border.BackgroundProperty, _chromeBrush);
                UseBrush(frame, Border.BorderBrushProperty, _lineBrush);
                break;
        }
    }

    /// <summary>
    /// The space between the children of a container with <paramref name="role"/> that puts them in
    /// <paramref name="direction"/>.
    /// </summary>
    public static double Spacing(ElementRole role, ContainerDirection direction) => role switch {
        ElementRole.Toolbar => 4,
        ElementRole.PageColumn => 16,
        ElementRole.ToastStack => 8,
        _ => direction == ContainerDirection.Vertical ? 4 : 8,
    };

    /// <summary>
    /// Gives a text and its frame the look of <paramref name="role"/>.
    /// </summary>
    public static void StyleText(ElementRole role, Border frame, TextBlock text) {
        switch (role) {
            case ElementRole.Badge:
                frame.Padding = new(6, 1);
                frame.CornerRadius = new(4);
                UseBrush(frame, Border.BackgroundProperty, _lineBrush);
                text.FontSize = _smallTextSize;
                break;
            case ElementRole.Caption:
                text.FontSize = _smallTextSize;
                UseBrush(text, TextBlock.ForegroundProperty, _dimmedTextBrush);
                break;
            case ElementRole.Paragraph:
                text.TextWrapping = TextWrapping.Wrap;
                break;
            case ElementRole.Strong:
                text.FontWeight = FontWeight.SemiBold;
                break;
            case ElementRole.Heading:
                text.FontSize = 16;
                text.FontWeight = FontWeight.SemiBold;
                break;
            case ElementRole.Description:
                text.TextWrapping = TextWrapping.Wrap;
                UseBrush(text, TextBlock.ForegroundProperty, _dimmedTextBrush);
                break;
            case ElementRole.PageTitle:
                frame.Padding = new(_pageMargin);
                text.FontSize = 28;
                text.TextWrapping = TextWrapping.Wrap;
                break;
        }
    }

    /// <summary>
    /// Gives a symbol the size of <paramref name="role"/>, and a mark its slot.
    /// </summary>
    public static void StyleSymbol(ElementRole role, TextBlock symbol) {
        symbol.FontSize = _symbolSize;

        switch (role) {
            case ElementRole.SmallSymbol:
                symbol.FontSize = _smallTextSize;
                break;
            case ElementRole.LargeSymbol:
                symbol.FontSize = 28;
                break;
            case ElementRole.Mark:
                symbol.Width = _markWidth;
                symbol.TextAlignment = TextAlignment.Center;
                break;
        }
    }

    /// <summary>
    /// Gives a picture the size and margin of <paramref name="role"/>.
    /// </summary>
    public static void StylePicture(ElementRole role, Image picture) {
        switch (role) {
            case ElementRole.AppIcon:
                picture.Width = 20;
                picture.Height = 20;
                picture.Margin = new(10, 0, 6, 0);
                break;
            case ElementRole.Flag:
                picture.Width = 21;
                picture.Height = 15;
                break;
        }
    }

    /// <summary>
    /// Shows <paramref name="drawn"/>, drawn for an element with <paramref name="role"/>, while
    /// <paramref name="shown"/> is true. A hidden mark keeps its space; every other hidden element takes none.
    /// </summary>
    public static void Show(ElementRole role, Control drawn, bool shown) {
        switch (role) {
            case ElementRole.Mark:
                drawn.Opacity = shown ? 1 : 0;
                break;
            default:
                drawn.IsVisible = shown;
                break;
        }
    }

    /// <summary>
    /// Sets <paramref name="property"/> of <paramref name="control"/> to the theme's brush named
    /// <paramref name="brush"/>, and again each time the theme changes it.
    /// </summary>
    private static void UseBrush(Control control, AvaloniaProperty property, string brush) =>
        control.Bind(property, control.GetResourceObservable(brush));
}