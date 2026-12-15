using Avalonia.Controls;
using PalworldRandomizer.Presentation.Strip;

namespace PalworldRandomizer.Views;

/// <summary>
/// One entry of the tab strip as drawn. Its content is the entry's tab or Undo item, or the entry itself for the plus,
/// which the strip's data templates draw, and the strip's control theme gives it its look.
/// </summary>
public sealed class StripEntryView : ContentControl {
    /// <summary>
    /// The pseudo-class of the entry of the selected tab.
    /// </summary>
    private const string SelectedPseudoClass = ":selected";

    /// <summary>
    /// Shows <paramref name="entry"/>.
    /// </summary>
    public StripEntryView(StripEntry entry) {
        Entry = entry;
        Content = entry.Tab ?? (object?)entry.ClosedTab ?? entry;
    }

    /// <summary>
    /// The entry that the view shows.
    /// </summary>
    public StripEntry Entry { get; }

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