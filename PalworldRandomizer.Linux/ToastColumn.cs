using PalworldRandomizer.Presentation.ToastDisplay;

namespace PalworldRandomizer.Linux;

/// <summary>
/// The toasts of an <see cref="IToastList"/> as a column of cards in the list's order, oldest at the top. Each card
/// shows its toast's title and text and an X that asks the list to close the toast. The column's <see cref="Widget"/>
/// keeps to the top right of the place it is put in, which is over the page.
/// </summary>
internal sealed class ToastColumn {
    /// <summary>
    /// The style class of a toast's card in the style sheet.
    /// </summary>
    private const string CardStyleClass = "toast";

    /// <summary>
    /// The style class of a toast's title in the style sheet.
    /// </summary>
    private const string TitleStyleClass = "toast-title";

    /// <summary>
    /// The style class of a toast's X in the style sheet.
    /// </summary>
    private const string CloseStyleClass = "toast-close";

    /// <summary>
    /// The text of the button that closes a toast.
    /// </summary>
    private const string CloseText = "×";

    /// <summary>
    /// The width in characters that a toast's title and text ask for, so that the card's width in the style sheet, and
    /// not the length of the text, sets where the text wraps.
    /// </summary>
    private const int TextWidthInCharacters = 1;

    /// <summary>
    /// The toasts that the column shows.
    /// </summary>
    private readonly IToastList toasts;

    /// <summary>
    /// The column that holds the cards.
    /// </summary>
    private readonly Gtk.Box column = Gtk.Box.New(Gtk.Orientation.Vertical, 0);

    /// <summary>
    /// The cards in the column, in the order of <see cref="IToastList.Toasts"/> when they were made.
    /// </summary>
    private IReadOnlyList<Gtk.Widget> cards = [];

    /// <summary>
    /// Shows the toasts of <paramref name="toasts"/> and draws them again on <paramref name="uiThread"/> whenever the
    /// list changes. Runs on GTK's thread.
    /// </summary>
    public ToastColumn(IToastList toasts, SynchronizationContext uiThread) {
        this.toasts = toasts;
        column.SetHalign(Gtk.Align.End);
        column.SetValign(Gtk.Align.Start);
        toasts.Changed += (_, _) => uiThread.Post(_ => Draw(), null);
        Draw();
    }

    /// <summary>
    /// The column of cards, to put over the page.
    /// </summary>
    public Gtk.Widget Widget => column;

    /// <summary>
    /// Replaces the cards in the column with one card per toast of <see cref="toasts"/>, in its order.
    /// </summary>
    private void Draw() {
        cards.ToList().ForEach(column.Remove);
        cards = [.. toasts.Toasts.Select(Card)];
        cards.ToList().ForEach(column.Append);
    }

    /// <summary>
    /// The card of <paramref name="toast"/>: its title above its text, and its X at the top right.
    /// </summary>
    private Gtk.Widget Card(Toast toast) {
        var title = WrappingLabel(toast.Title);
        title.AddCssClass(TitleStyleClass);
        var texts = Gtk.Box.New(Gtk.Orientation.Vertical, 0);
        texts.SetHexpand(true);
        texts.Append(title);
        texts.Append(WrappingLabel(toast.Text));
        var card = Gtk.Box.New(Gtk.Orientation.Horizontal, 0);
        card.AddCssClass(CardStyleClass);
        card.Append(texts);
        card.Append(CloseButton(toast));
        return card;
    }

    /// <summary>
    /// The X of <paramref name="toast"/>'s card, which asks <see cref="toasts"/> to close the toast.
    /// </summary>
    private Gtk.Button CloseButton(Toast toast) {
        var close = Gtk.Button.NewWithLabel(CloseText);
        close.AddCssClass(CloseStyleClass);
        close.SetValign(Gtk.Align.Start);
        close.OnClicked += (_, _) => toasts.Close(toast);
        return close;
    }

    /// <summary>
    /// A label that shows <paramref name="text"/> from its left edge and wraps it at the width it is given, between
    /// words and inside a word that does not fit.
    /// </summary>
    private static Gtk.Label WrappingLabel(string text) {
        var label = Gtk.Label.New(text);
        label.SetXalign(0);
        label.SetWrap(true);
        label.SetWrapMode(Pango.WrapMode.WordChar);
        label.SetMaxWidthChars(TextWidthInCharacters);
        return label;
    }
}