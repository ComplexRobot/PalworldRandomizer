namespace PalworldRandomizer.Linux;

/// <summary>
/// The widget that draws one page, which stops following that page when disposed.
/// </summary>
internal interface IPageView : IDisposable {
    /// <summary>
    /// The widget that draws the page.
    /// </summary>
    Gtk.Widget Widget { get; }
}