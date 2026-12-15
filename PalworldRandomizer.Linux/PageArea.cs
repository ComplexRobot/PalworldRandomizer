namespace PalworldRandomizer.Linux;

/// <summary>
/// The page area under the title row: the place of the history buttons at its top and the place of the selected tab's
/// page below them, with the place of the toasts over the top right of both.
/// </summary>
internal static class PageArea {
    /// <summary>
    /// The style class of the place of the history buttons.
    /// </summary>
    private const string HistoryClass = "history";

    /// <summary>
    /// The style class of the place of the toasts.
    /// </summary>
    private const string ToastsClass = "toasts";

    /// <summary>
    /// Builds the page area, which takes the width and height that the window leaves it.
    /// </summary>
    /// <returns>
    /// The page area and its three places, each empty: <c>History</c>, a row for the history buttons; <c>Page</c>, a
    /// column for the page, which takes the height under the history buttons; and <c>Toasts</c>, a column for the
    /// toasts, laid over the top right of the page area.
    /// </returns>
    public static (Gtk.Widget Area, Gtk.Box History, Gtk.Box Page, Gtk.Box Toasts) Build() {
        var history = Gtk.Box.New(Gtk.Orientation.Horizontal, 0);
        history.AddCssClass(HistoryClass);
        var page = Gtk.Box.New(Gtk.Orientation.Vertical, 0);
        page.SetVexpand(true);
        var historyAndPage = Gtk.Box.New(Gtk.Orientation.Vertical, 0);
        historyAndPage.Append(history);
        historyAndPage.Append(page);
        var toasts = Gtk.Box.New(Gtk.Orientation.Vertical, 0);
        toasts.AddCssClass(ToastsClass);
        toasts.SetHalign(Gtk.Align.End);
        toasts.SetValign(Gtk.Align.Start);
        var area = Gtk.Overlay.New();
        area.SetChild(historyAndPage);
        area.AddOverlay(toasts);
        area.SetHexpand(true);
        area.SetVexpand(true);
        return (area, history, page, toasts);
    }
}