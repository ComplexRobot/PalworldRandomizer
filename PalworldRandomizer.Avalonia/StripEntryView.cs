using Avalonia.Controls;
using PalworldRandomizer.Presentation.Strip;

namespace PalworldRandomizer.Avalonia;

/// <summary>
/// One entry of the tab strip as drawn. The drawn strip puts the drawn content of the entry into it, and the strip's
/// control theme gives it its look.
/// </summary>
/// <param name="entry">The entry that the view shows.</param>
public sealed class StripEntryView(StripEntry entry) : ContentControl {
    /// <summary>
    /// The pseudo-class of the entry of the selected tab.
    /// </summary>
    private const string SelectedPseudoClass = ":selected";

    /// <summary>
    /// The entry that the view shows.
    /// </summary>
    public StripEntry Entry { get; } = entry;

    /// <summary>
    /// Whether the entry is the one of the selected tab, which the strip's theme draws as selected.
    /// </summary>
    public bool IsSelected {
        get;
        set {
            field = value;
            PseudoClasses.Set(SelectedPseudoClass, value);
        }
    }
}