using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;
using PalworldRandomizer.Presentation.Elements;

namespace PalworldRandomizer.Windows;

/// <summary>
/// The look of each role of the containers, texts, symbols and pictures that <see cref="FrameworkDrawing"/> makes, as
/// the Avalonia views give the same parts in the dark theme. A role that a kind has no look for leaves the kind's
/// standard look.
/// </summary>
internal static class RoleTable {
    /// <summary>
    /// The font size of small text.
    /// </summary>
    private const double SmallTextSize = 12;

    /// <summary>
    /// The font size of a symbol at the size of the text.
    /// </summary>
    private const double SymbolSize = 16;

    /// <summary>
    /// The width of the slot of a <see cref="ElementRole.Mark"/>.
    /// </summary>
    private const double MarkWidth = 20;

    /// <summary>
    /// The width that a <see cref="ElementRole.PageColumn"/> takes at most, its margin included.
    /// </summary>
    private const double PageColumnWidth = 720 + 2 * PageMargin;

    /// <summary>
    /// The margin around a page column and a page title.
    /// </summary>
    private const double PageMargin = 32;

    /// <summary>
    /// The color of dimmed text, also of the entries of the tab strip other than the selected tab's.
    /// </summary>
    public static SolidColorBrush DimmedText => new(Color.FromArgb(0x99, 0xFF, 0xFF, 0xFF));

    /// <summary>
    /// The color of lines and of the background of a badge.
    /// </summary>
    private static SolidColorBrush Line => new(Color.FromArgb(0x33, 0xFF, 0xFF, 0xFF));

    /// <summary>
    /// The background of the status bar and of a toast.
    /// </summary>
    private static SolidColorBrush Chrome => new(Color.FromRgb(0x2B, 0x2B, 0x2B));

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
                frame.BorderBrush = Line;
                frame.BorderThickness = new(0, 0, 0, 1);
                break;
            case ElementRole.PageColumn:
                frame.MaxWidth = PageColumnWidth;
                frame.Padding = new(PageMargin);
                break;
            case ElementRole.StatusBar:
                frame.Height = 24;
                frame.Background = Chrome;
                break;
            case ElementRole.ToastStack:
                frame.HorizontalAlignment = HorizontalAlignment.Right;
                frame.VerticalAlignment = VerticalAlignment.Top;
                frame.Padding = new(0, 8, 8, 0);
                break;
            case ElementRole.Toast:
                frame.Width = 350;
                frame.Background = Chrome;
                frame.BorderBrush = Line;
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
                frame.Background = Line;
                frame.CornerRadius = new(4);
                text.FontSize = SmallTextSize;
                break;
            case ElementRole.Caption:
                text.FontSize = SmallTextSize;
                text.Foreground = DimmedText;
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
                text.Foreground = DimmedText;
                break;
            case ElementRole.PageTitle:
                frame.Padding = new(PageMargin);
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
            _ => SymbolSize,
        };

        if (role == ElementRole.Mark) {
            symbol.Width = MarkWidth;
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