using Dock.Model.Mvvm.Controls;

namespace PalworldRandomizer.Views;

/// <summary>
/// One entry of the tab strip as a document of Dock: a tab, an Undo item or the plus.
/// </summary>
public sealed class TabStripEntry : Document {
    /// <summary>
    /// What the document stands for: an <see cref="Presentation.ViewModels.ITabViewModel"/>, an
    /// <see cref="Presentation.ViewModels.IClosedTabViewModel"/> or the <see cref="PlusEntry"/>.
    /// </summary>
    public required object Entry { get; init; }
}