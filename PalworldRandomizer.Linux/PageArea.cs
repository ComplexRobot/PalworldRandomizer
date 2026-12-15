namespace PalworldRandomizer.Linux;

/// <summary>
/// The page area under the title row: the place of the history buttons at its top and the place of the selected tab's
/// page below them, with the place of the toasts over the top right of both. Each place starts empty.
/// </summary>
internal sealed class PageArea {
    /// <summary>
    /// The style class of the place of the history buttons.
    /// </summary>
    private const string HistoryClass = "history";

    /// <summary>
    /// The style class of the place of the toasts.
    /// </summary>
    private const string ToastsClass = "toasts";

    /// <summary>
    /// Builds the page area, which takes the width and height that the window leaves it, with its places.
    /// </summary>
    public PageArea() {
        History.AddCssClass(HistoryClass);
        Page.SetVexpand(true);
        var historyAndPage = Gtk.Box.New(Gtk.Orientation.Vertical, 0);
        historyAndPage.Append(History);
        historyAndPage.Append(Page);
        Toasts.AddCssClass(ToastsClass);
        Toasts.SetHalign(Gtk.Align.End);
        Toasts.SetValign(Gtk.Align.Start);
        Area.SetChild(historyAndPage);
        Area.AddOverlay(Toasts);
        Area.SetHexpand(true);
        Area.SetVexpand(true);
    }

    /// <summary>
    /// The page area itself, which the window puts under the title row.
    /// </summary>
    public Gtk.Overlay Area { get; } = Gtk.Overlay.New();

    /// <summary>
    /// The place of the history buttons: a row at the top of the page area.
    /// </summary>
    public Gtk.Box History { get; } = Gtk.Box.New(Gtk.Orientation.Horizontal, 0);

    /// <summary>
    /// The place of the selected tab's page: a column that takes the height under the history buttons.
    /// </summary>
    public Gtk.Box Page { get; } = Gtk.Box.New(Gtk.Orientation.Vertical, 0);

    /// <summary>
    /// The place of the toasts: a column laid over the top right of the page area.
    /// </summary>
    public Gtk.Box Toasts { get; } = Gtk.Box.New(Gtk.Orientation.Vertical, 0);
}