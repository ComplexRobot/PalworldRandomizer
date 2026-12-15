using CommunityToolkit.Mvvm.ComponentModel;

namespace PalworldRandomizer.Presentation.ViewModels;

/// <summary>
/// The Undo item that <paramref name="closedTab"/> left in its place when it was closed.
/// </summary>
public sealed class ClosedTabViewModel(ITabViewModel closedTab) : ObservableObject, IClosedTabViewModel {
    /// <inheritdoc/>
    public ITabViewModel ClosedTab { get; } = closedTab;
}