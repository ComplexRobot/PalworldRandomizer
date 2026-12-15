using PalworldRandomizer.Presentation.Localization;
using PalworldRandomizer.Presentation.Symbols;

namespace PalworldRandomizer.Linux;

/// <summary>
/// The language drop-down of the header bar, built from the rows of <paramref name="languageRows"/>: a button with the
/// flag of the current language and a chevron, which opens the list of the languages under it. A row shows a check
/// mark on the current language, the flag and the name, and a click on it chooses its language. The list scrolls when
/// its rows do not all fit. <paramref name="symbols"/> gives the chevron and the check mark, and
/// <paramref name="flagPicture"/> the picture of the flag of a country code.
/// </summary>
internal sealed class LanguageSelector(ILanguageRows languageRows, ISymbolCharacters symbols,
    Func<string, Gdk.Paintable> flagPicture) {
    /// <summary>
    /// The style class of the drop-down's button.
    /// </summary>
    private const string SelectorClass = "language-selector";

    /// <summary>
    /// The style class of a flag picture.
    /// </summary>
    private const string FlagClass = "language-flag";

    /// <summary>
    /// The style class of the chevron on the button.
    /// </summary>
    private const string ChevronClass = "language-chevron";

    /// <summary>
    /// The style class of the check mark of a row.
    /// </summary>
    private const string CheckMarkClass = "language-check-mark";

    /// <summary>
    /// The style class of the column that holds the check mark of a row.
    /// </summary>
    private const string CheckMarkColumnClass = "language-check-mark-column";

    /// <summary>
    /// The space in pixels between the flag and the chevron on the button.
    /// </summary>
    private const int ButtonSpacing = 6;

    /// <summary>
    /// The space in pixels between the check mark, the flag and the name of a row.
    /// </summary>
    private const int RowSpacing = 8;

    /// <summary>
    /// The drop-down's button with its list.
    /// </summary>
    public Gtk.MenuButton Build() {
        var selector = Gtk.MenuButton.New();
        selector.AddCssClass(SelectorClass);
        selector.SetChild(ButtonContent());
        selector.SetPopover(RowList(selector));
        return selector;
    }

    /// <summary>
    /// The content of the button: the flag of each row, shown while that row is current, and the chevron.
    /// </summary>
    private Gtk.Box ButtonContent() {
        var content = Gtk.Box.New(Gtk.Orientation.Horizontal, ButtonSpacing);
        languageRows.Rows.Select(row => ShownWhileCurrent(Flag(row), row)).ToList().ForEach(content.Append);
        content.Append(Symbol(symbols.ChevronDown, ChevronClass));
        return content;
    }

    /// <summary>
    /// The list that <paramref name="selector"/> opens under itself with their right edges aligned: one row per
    /// language, in a box that scrolls when the rows do not all fit.
    /// </summary>
    private Gtk.Popover RowList(Gtk.MenuButton selector) {
        var rows = Gtk.Box.New(Gtk.Orientation.Vertical, 0);
        languageRows.Rows.Select(row => Row(selector, row)).ToList().ForEach(rows.Append);
        var scroller = Gtk.ScrolledWindow.New();
        scroller.SetPolicy(Gtk.PolicyType.Never, Gtk.PolicyType.Automatic);
        scroller.SetPropagateNaturalHeight(true);
        scroller.SetChild(rows);
        var list = Gtk.Popover.New();
        list.SetHasArrow(false);
        list.SetHalign(Gtk.Align.End);
        list.SetChild(scroller);
        return list;
    }

    /// <summary>
    /// The row of <paramref name="row"/> in the list: a button without a frame that shows the check mark while the row
    /// is current, the flag and the name, and that chooses the row's language and closes the list of
    /// <paramref name="selector"/> on a click.
    /// </summary>
    private Gtk.Button Row(Gtk.MenuButton selector, ILanguageRow row) {
        var name = Gtk.Label.New(row.Name);
        name.SetXalign(0);
        var content = Gtk.Box.New(Gtk.Orientation.Horizontal, RowSpacing);
        content.Append(CheckMarkColumn(row));
        content.Append(Flag(row));
        content.Append(name);
        var button = Gtk.Button.New();
        button.SetHasFrame(false);
        button.SetChild(content);
        button.OnClicked += (_, _) => Choose(selector, row);
        return button;
    }

    /// <summary>
    /// The column of a row that holds the check mark, shown while <paramref name="row"/> is current. The column keeps
    /// its width while the check mark is hidden.
    /// </summary>
    private Gtk.Box CheckMarkColumn(ILanguageRow row) {
        var column = Gtk.Box.New(Gtk.Orientation.Horizontal, 0);
        column.AddCssClass(CheckMarkColumnClass);
        column.Append(ShownWhileCurrent(Symbol(symbols.Checkmark, CheckMarkClass), row));
        return column;
    }

    /// <summary>
    /// The picture of the flag of <paramref name="row"/>'s country code.
    /// </summary>
    private Gtk.Image Flag(ILanguageRow row) {
        var picture = Gtk.Image.NewFromPaintable(flagPicture(row.CountryCode));
        picture.AddCssClass(FlagClass);
        return picture;
    }

    /// <summary>
    /// Chooses the language of <paramref name="row"/> and closes the list of <paramref name="selector"/>.
    /// </summary>
    private void Choose(Gtk.MenuButton selector, ILanguageRow row) {
        languageRows.Choose(row);
        selector.Popdown();
    }

    /// <summary>
    /// A text with the symbol <paramref name="character"/> of the Fluent symbol font, with the style class
    /// <paramref name="styleClass"/>.
    /// </summary>
    private static Gtk.Label Symbol(string character, string styleClass) {
        var symbol = Gtk.Label.New(character);
        symbol.AddCssClass(styleClass);
        return symbol;
    }

    /// <summary>
    /// Shows <paramref name="widget"/> while <paramref name="row"/> is the current row, and returns it.
    /// </summary>
    private static Gtk.Widget ShownWhileCurrent(Gtk.Widget widget, ILanguageRow row) {
        widget.SetVisible(row.IsCurrent);
        row.PropertyChanged += (_, _) => widget.SetVisible(row.IsCurrent);
        return widget;
    }
}