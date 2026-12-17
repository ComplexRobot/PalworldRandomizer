using System.Windows;
using System.Windows.Controls;
using PalworldRandomizer.Presentation.Elements;

namespace PalworldRandomizer.Wpf;

/// <summary>
/// The look of each role of the containers, texts, symbols and pictures that <see cref="FrameworkDrawing"/> makes, as
/// the Avalonia views give the same parts. Colors are the Fluent theme's resources, so they follow the theme's light or
/// dark look. A role that a kind has no look for leaves the kind's standard look.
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
    /// The width that a <see cref="ElementRole.PageColumn"/> takes at most, its margin included.
    /// </summary>
    private const double _pageColumnWidth = 720 + 2 * _pageMargin;

    /// <summary>
    /// The margin around a page column and a page title.
    /// </summary>
    private const double _pageMargin = 32;

    /// <summary>
    /// The theme's brush of dimmed text, also of the entries of the tab strip other than the selected tab's.
    /// </summary>
    public const string DimmedTextBrush = "TextFillColorSecondaryBrush";

    /// <summary>
    /// The theme's brush of lines and of the background of a badge.
    /// </summary>
    private const string _lineBrush = "SurfaceStrokeColorDefaultBrush";

    /// <summary>
    /// The theme's brush of the background of the tab strip, the status bar and a toast.
    /// </summary>
    public const string ChromeBrush = "SystemFillColorSolidNeutralBackgroundBrush";

    /// <summary>
    /// Gives the frame of a container the look of <paramref name="role"/>.
    /// </summary>
    public static void StyleContainer(ElementRole role, Border frame) {
        switch (role) {
            case ElementRole.Toolbar:
                frame.Padding = new(8, 4, 8, 4);
                break;
            case ElementRole.TitleRow:
                frame.Padding = new(12, 6, 12, 6);
                frame.SetResourceReference(Border.BorderBrushProperty, _lineBrush);
                frame.BorderThickness = new(0, 0, 0, 1);
                break;
            case ElementRole.PageColumn:
                frame.MaxWidth = _pageColumnWidth;
                frame.Padding = new(_pageMargin);
                break;
            case ElementRole.StatusBar:
                frame.Height = 24;
                frame.SetResourceReference(Border.BackgroundProperty, ChromeBrush);
                break;
            case ElementRole.ToastStack:
                frame.HorizontalAlignment = HorizontalAlignment.Right;
                frame.VerticalAlignment = VerticalAlignment.Top;
                frame.Padding = new(0, 8, 8, 0);
                break;
            case ElementRole.Toast:
                frame.Width = 350;
                frame.SetResourceReference(Border.BackgroundProperty, ChromeBrush);
                frame.SetResourceReference(Border.BorderBrushProperty, _lineBrush);
                frame.BorderThickness = new(1);
                frame.CornerRadius = new(4);
                frame.Padding = new(12, 8, 8, 12);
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
                frame.Padding = new(6, 1, 6, 1);
                frame.SetResourceReference(Border.BackgroundProperty, _lineBrush);
                frame.CornerRadius = new(4);
                text.FontSize = _smallTextSize;
                break;
            case ElementRole.Caption:
                text.FontSize = _smallTextSize;
                text.SetResourceReference(TextBlock.ForegroundProperty, DimmedTextBrush);
                break;
            case ElementRole.Paragraph:
                text.TextWrapping = TextWrapping.Wrap;
                break;
            case ElementRole.Strong:
                text.FontWeight = FontWeights.SemiBold;
                break;
            case ElementRole.Heading:
                text.FontSize = 16;
                text.FontWeight = FontWeights.SemiBold;
                break;
            case ElementRole.Description:
                text.TextWrapping = TextWrapping.Wrap;
                text.SetResourceReference(TextBlock.ForegroundProperty, DimmedTextBrush);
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
        symbol.FontSize = role switch {
            ElementRole.SmallSymbol => 12,
            ElementRole.LargeSymbol => 28,
            _ => _symbolSize,
        };

        if (role == ElementRole.Mark) {
            symbol.Width = _markWidth;
            symbol.TextAlignment = TextAlignment.Center;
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
    /// How an element with <paramref name="role"/> is hidden while it is not shown: a mark keeps its space, every
    /// other element takes none.
    /// </summary>
    public static Visibility HiddenVisibility(ElementRole role) =>
        role == ElementRole.Mark ? Visibility.Hidden : Visibility.Collapsed;
}