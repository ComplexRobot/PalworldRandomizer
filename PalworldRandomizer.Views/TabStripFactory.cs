using Avalonia.Threading;
using Dock.Model.Core;
using Dock.Model.Mvvm;
using PalworldRandomizer.Presentation.ViewModels;

namespace PalworldRandomizer.Views;

/// <summary>
/// Dock's factory for the documents of the tab strip. It lets Dock drag no entry, and it hands a close that Dock asks
/// for to the shell, which leaves an Undo item in the tab's place.
/// </summary>
public sealed class TabStripFactory(IShellViewModel shell) : Factory, IDockItemDragPolicy {
    /// <summary>
    /// Asks the shell to close the tab of <paramref name="dockable"/> once Dock's handling of the press is over.
    /// </summary>
    public override void CloseDockable(IDockable? dockable) {
        if (dockable is TabStripEntry { Entry: ITabViewModel tab }) {
            Dispatcher.UIThread.Post(() => shell.CloseTabCommand.Execute(tab));
        }
    }

    /// <summary>
    /// Lets Dock drag no entry, because the strip moves a dragged tab itself.
    /// </summary>
    public bool CanDragItem(IDockable dockable) => false;

    /// <summary>
    /// Lets Dock reorder no entry, because the strip moves a dragged tab itself.
    /// </summary>
    public bool CanReorderItem(IDockable dockable) => false;
}