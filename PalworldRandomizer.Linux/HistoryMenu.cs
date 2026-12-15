using System.Windows.Input;
using PalworldRandomizer.Presentation.ViewModels;

namespace PalworldRandomizer.Linux;

/// <summary>
/// The list of history entries that opens under a history button, where a click on an entry makes it current.
/// </summary>
internal sealed class HistoryMenu {
    /// <summary>
    /// The alignment of an entry's text in its item, at the item's start.
    /// </summary>
    private const float EntryTextAlignment = 0;

    /// <summary>
    /// The pop-up that holds the items.
    /// </summary>
    private readonly Gtk.Popover popover = Gtk.Popover.New();

    /// <summary>
    /// Builds the menu, closed, so that it opens below <paramref name="button"/> with their left edges aligned.
    /// </summary>
    public HistoryMenu(Gtk.Widget button) {
        popover.SetParent(button);
        popover.SetPosition(Gtk.PositionType.Bottom);
        popover.SetHalign(Gtk.Align.Start);
        popover.SetHasArrow(false);
    }

    /// <summary>
    /// Opens the menu with one item per entry of <paramref name="entries"/>, in their order, where a click on an item
    /// closes the menu and runs <paramref name="goTo"/> with the item's entry.
    /// </summary>
    public void Open(IReadOnlyList<HistoryEntry> entries, ICommand goTo) {
        var items = Gtk.Box.New(Gtk.Orientation.Vertical, 0);
        entries.Select(entry => Item(entry, goTo)).ToList().ForEach(items.Append);
        popover.SetChild(items);
        popover.Popup();
    }

    /// <summary>
    /// An item that shows the text of <paramref name="entry"/>, and on a click closes the menu and runs
    /// <paramref name="goTo"/> with <paramref name="entry"/>.
    /// </summary>
    private Gtk.Button Item(HistoryEntry entry, ICommand goTo) {
        var text = Gtk.Label.New(entry.Text);
        text.SetXalign(EntryTextAlignment);
        var item = Gtk.Button.New();
        item.SetChild(text);
        item.SetHasFrame(false);
        item.OnClicked += (_, _) => {
            popover.Popdown();
            goTo.Execute(entry);
        };
        return item;
    }
}