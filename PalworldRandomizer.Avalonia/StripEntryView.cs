using Avalonia.Controls;

namespace PalworldRandomizer.Avalonia;

/// <summary>
/// One entry of the tab strip as drawn. It shows the drawn content of its entry, and the strip's control theme gives
/// it its look.
/// </summary>
public sealed class StripEntryView : ContentControl {
    /// <summary>
    /// The pseudo-class of the entry of the selected tab.
    /// </summary>
    private const string _selectedPseudoClass = ":selected";

    /// <summary>
    /// Whether the entry is the one of the selected tab, which the strip's theme draws as selected.
    /// </summary>
    public bool IsSelected {
        get;
        set {
            field = value;
            PseudoClasses.Set(_selectedPseudoClass, value);
        }
    }
}