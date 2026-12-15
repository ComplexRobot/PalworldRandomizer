using System.ComponentModel;

namespace PalworldRandomizer.Presentation.ViewModels;

/// <summary>
/// The Undo item that a closed tab leaves in its place for a while.
/// </summary>
public interface IClosedTabViewModel : INotifyPropertyChanged {
    /// <summary>
    /// The closed tab, which the item brings back with its page and history.
    /// </summary>
    ITabViewModel ClosedTab { get; }
}