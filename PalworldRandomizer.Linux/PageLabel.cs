namespace PalworldRandomizer.Linux;

/// <summary>
/// Makes the labels of the pages, with their text at the start of the line.
/// </summary>
internal static class PageLabel {
    /// <summary>
    /// The horizontal alignment that puts a label's text at the start of its line.
    /// </summary>
    private const float StartAlignment = 0;

    /// <summary>
    /// A label of <paramref name="text"/> on one line.
    /// </summary>
    public static Gtk.Label New(string text) {
        var label = Gtk.Label.New(text);
        label.SetXalign(StartAlignment);
        return label;
    }

    /// <summary>
    /// A label of <paramref name="text"/> that wraps its text at words, and inside a word that is too long for a line.
    /// </summary>
    public static Gtk.Label NewWrapping(string text) {
        Gtk.Label label = New(text);
        label.SetWrap(true);
        label.SetWrapMode(Pango.WrapMode.WordChar);
        return label;
    }
}