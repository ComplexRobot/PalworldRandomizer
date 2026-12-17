using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;
using PalworldRandomizer.Presentation.Elements;

namespace PalworldRandomizer.Wpf;

/// <summary>
/// The look of each role of a button: its padding, frame, background and alignment. A role that is not in the table
/// keeps the look of the theme.
/// </summary>
internal static class InputRoles {
    /// <summary>
    /// The padding of a button with the standard padding.
    /// </summary>
    private static readonly Thickness _buttonPadding = new(8, 5, 8, 6);

    /// <summary>
    /// The padding of a flat button with little padding.
    /// </summary>
    private static readonly Thickness _smallButtonPadding = new(4);

    /// <summary>
    /// The space around a flat button with little padding, which reaches into the padding at the right of its row.
    /// </summary>
    private static readonly Thickness _smallButtonMargin = new(4, 0, -6, 0);

    /// <summary>
    /// The padding of a button over the whole width of its container.
    /// </summary>
    private static readonly Thickness _largeButtonPadding = new(16, 12, 16, 12);

    /// <summary>
    /// The look of each role, which sets it on a button.
    /// </summary>
    private static readonly IReadOnlyDictionary<ElementRole, Action<Control>> _looks =
        new Dictionary<ElementRole, Action<Control>> {
            [ElementRole.Plain] = button => button.Padding = _buttonPadding,
            [ElementRole.FlatButton] = MakeFlat,
            [ElementRole.SmallFlatButton] = button => {
                MakeFlat(button);
                button.Padding = _smallButtonPadding;
                button.Margin = _smallButtonMargin;
                button.Focusable = false;
            },
            [ElementRole.LargeButton] = button => {
                button.Padding = _largeButtonPadding;
                button.HorizontalAlignment = HorizontalAlignment.Stretch;
                button.HorizontalContentAlignment = HorizontalAlignment.Left;
            },
        };

    /// <summary>
    /// Sets the look of <paramref name="role"/> on <paramref name="button"/>, and leaves the button as it is when the
    /// role has no look in the table.
    /// </summary>
    public static void Apply(Control button, ElementRole role) {
        if (_looks.TryGetValue(role, out Action<Control>? look)) {
            look(button);
        }
    }

    /// <summary>
    /// Gives <paramref name="button"/> the standard padding and no background or frame of its own, so that it shows
    /// them only in the theme's look of a button under the pointer.
    /// </summary>
    private static void MakeFlat(Control button) {
        button.Padding = _buttonPadding;
        button.Background = Brushes.Transparent;
        button.BorderBrush = Brushes.Transparent;
    }
}