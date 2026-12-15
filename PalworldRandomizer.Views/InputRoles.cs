using Avalonia.Controls;
using Avalonia.Layout;
using Avalonia.Media;
using PalworldRandomizer.Presentation.Elements;

namespace PalworldRandomizer.Views;

/// <summary>
/// The look of each role of a button and of a row of a pop-up list, as the Avalonia views give the same buttons: the
/// padding, background, frame and alignment, and for a tab's close button no focus and a click on the press.
/// </summary>
internal static class InputRoles {
    /// <summary>
    /// The look of each role of a button, which sets it on the button. A plain button keeps the theme's look.
    /// </summary>
    private static readonly IReadOnlyDictionary<ElementRole, Action<Button>> Looks =
        new Dictionary<ElementRole, Action<Button>> {
            [ElementRole.Plain] = static _ => { },
            [ElementRole.FlatButton] = static button => button.Background = Brushes.Transparent,
            [ElementRole.SmallFlatButton] = static button => {
                button.Background = Brushes.Transparent;
                button.Padding = new(4);
                button.Margin = new(4, 0, -6, 0);
                button.Focusable = false;
                button.ClickMode = ClickMode.Press;
            },
            [ElementRole.LargeButton] = static button => {
                button.Padding = new(16, 12);
                button.HorizontalAlignment = HorizontalAlignment.Stretch;
                button.HorizontalContentAlignment = HorizontalAlignment.Left;
            },
        };

    /// <summary>
    /// Sets the look of <paramref name="role"/> on <paramref name="button"/>.
    /// </summary>
    public static void Apply(Button button, ElementRole role) => Looks[role](button);

    /// <summary>
    /// Sets the look of a row of a pop-up list on <paramref name="row"/>: no background or frame of its own, over the
    /// width of the list, with its content at the left.
    /// </summary>
    public static void ApplyListRow(Button row) {
        row.Background = Brushes.Transparent;
        row.BorderThickness = new(0);
        row.HorizontalAlignment = HorizontalAlignment.Stretch;
        row.HorizontalContentAlignment = HorizontalAlignment.Left;
    }
}