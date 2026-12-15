using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;
using PalworldRandomizer.Presentation.Elements;

namespace PalworldRandomizer.Wpf;

/// <summary>
/// The look of each role of a button: its padding, frame, background and alignment. A role that is not in the table
/// keeps the look of the theme. The backgrounds of a large button come from the theme's colors, so they follow its
/// light or dark look.
/// </summary>
internal static class InputRoles {
    /// <summary>
    /// The padding of a button with the standard padding.
    /// </summary>
    private static readonly Thickness ButtonPadding = new(8, 5, 8, 6);

    /// <summary>
    /// The padding of a flat button with little padding.
    /// </summary>
    private static readonly Thickness SmallButtonPadding = new(4);

    /// <summary>
    /// The space around a flat button with little padding, which reaches into the padding at the right of its row.
    /// </summary>
    private static readonly Thickness SmallButtonMargin = new(4, 0, -6, 0);

    /// <summary>
    /// The padding of a button over the whole width of its container.
    /// </summary>
    private static readonly Thickness LargeButtonPadding = new(16, 12, 16, 12);

    /// <summary>
    /// The theme's color that a large button shows in place of each of the theme's button backgrounds: the alternative
    /// control fills, whose steps from rest to under the pointer to pressed show in both the light and the dark look.
    /// </summary>
    private static readonly IReadOnlyDictionary<string, string> LargeButtonBackgrounds =
        new Dictionary<string, string> {
            ["ButtonBackground"] = "ControlAltFillColorSecondary",
            ["ButtonBackgroundPointerOver"] = "ControlAltFillColorTertiary",
            ["ButtonBackgroundPressed"] = "ControlAltFillColorQuarternary",
        };

    /// <summary>
    /// The look of each role, which sets it on a button.
    /// </summary>
    private static readonly IReadOnlyDictionary<ElementRole, Action<Control>> Looks =
        new Dictionary<ElementRole, Action<Control>> {
            [ElementRole.Plain] = button => button.Padding = ButtonPadding,
            [ElementRole.FlatButton] = MakeFlat,
            [ElementRole.SmallFlatButton] = button => {
                MakeFlat(button);
                button.Padding = SmallButtonPadding;
                button.Margin = SmallButtonMargin;
                button.Focusable = false;
            },
            [ElementRole.LargeButton] = button => {
                button.Padding = LargeButtonPadding;
                button.HorizontalAlignment = HorizontalAlignment.Stretch;
                button.HorizontalContentAlignment = HorizontalAlignment.Left;
                LargeButtonBackgrounds.ToList().ForEach(pair => button.Resources[pair.Key] = ThemeBrush(pair.Value));
            },
        };

    /// <summary>
    /// Sets the look of <paramref name="role"/> on <paramref name="button"/>, and leaves the button as it is when the
    /// role has no look in the table.
    /// </summary>
    public static void Apply(Control button, ElementRole role) {
        if (Looks.TryGetValue(role, out Action<Control>? look)) {
            look(button);
        }
    }

    /// <summary>
    /// Gives <paramref name="button"/> the standard padding and no background or frame of its own, so that it shows
    /// them only in the theme's look of a button under the pointer.
    /// </summary>
    private static void MakeFlat(Control button) {
        button.Padding = ButtonPadding;
        button.Background = Brushes.Transparent;
        button.BorderBrush = Brushes.Transparent;
    }

    /// <summary>
    /// A brush in the theme's color named <paramref name="colorKey"/>, which changes with the theme.
    /// </summary>
    private static SolidColorBrush ThemeBrush(string colorKey) {
        SolidColorBrush brush = new();
        brush.SetValue(SolidColorBrush.ColorProperty, new DynamicResourceExtension(colorKey).ProvideValue(null));
        return brush;
    }
}