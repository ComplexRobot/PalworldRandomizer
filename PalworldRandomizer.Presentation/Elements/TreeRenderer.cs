using System.Runtime.CompilerServices;
using PalworldRandomizer.Presentation.Strip;

namespace PalworldRandomizer.Presentation.Elements;

/// <summary>
/// Draws the elements of the window's tree with the objects of a UI framework, which
/// <see cref="IFrameworkDrawing{TDrawn}"/> makes and sets. Picks the drawing by the kind of each element, hands the
/// framework each value that an element carries, again on the UI thread after each change of the element, and hands
/// each input that the framework reports to its element.
/// </summary>
/// <typeparam name="TDrawn">The framework's type of a drawn object.</typeparam>
/// <param name="drawing">Makes and sets the framework's objects.</param>
public sealed class TreeRenderer<TDrawn>(IFrameworkDrawing<TDrawn> drawing) where TDrawn : class {
    /// <summary>
    /// The drawn object of each element that this renderer drew and that is still alive.
    /// </summary>
    private readonly ConditionalWeakTable<Element, TDrawn> _drawnElements = [];

    /// <summary>
    /// The drawn object of <paramref name="element"/>: on the first call for the element a new one, which draws the
    /// elements below it and follows the element's changes, and on each later call the same one.
    /// </summary>
    /// <exception cref="ArgumentOutOfRangeException">
    /// The element is of a kind that this class does not draw.
    /// </exception>
    public TDrawn Draw(Element element) => _drawnElements.GetValue(element, DrawNew);

    /// <summary>
    /// Draws <paramref name="element"/> and the elements below it, gives the drawn object the element's accessible name
    /// while the element has one, and keeps it shown while the element is shown and enabled while it is enabled. A
    /// button with a pop-up list is drawn together with the pop-up.
    /// </summary>
    /// <exception cref="ArgumentOutOfRangeException">
    /// The element is of a kind that this class does not draw.
    /// </exception>
    private TDrawn DrawNew(Element element) {
        TDrawn control = Follow(element, DrawKind(element), drawn => {
            if (element.AccessibleName is { } name) {
                drawing.SetAccessibleName(drawn, name);
            }
        });
        TDrawn whole = element is ButtonElement { PopUp: { } list } ? WithPopUp(control, list) : control;
        return Follow(element, whole, drawn => {
            drawing.SetShown(drawn, element.Role, element.IsShown);
            drawing.SetEnabled(drawn, element.IsEnabled);
        });
    }

    /// <summary>
    /// Draws <paramref name="element"/> by its kind, with the values of its kind.
    /// </summary>
    /// <exception cref="ArgumentOutOfRangeException">
    /// The element is of a kind that this class does not draw.
    /// </exception>
    private TDrawn DrawKind(Element element) => element switch {
        WindowElement window =>
            Follow(window, drawing.MakeWindow(Draw(window.Content)), drawn => drawing.SetTitle(drawn, window.Title)),
        ContainerElement container => DrawContainer(container),
        TextElement text => Follow(text, drawing.MakeText(text.Role), drawn => drawing.SetText(drawn, text.Text)),
        SymbolElement symbol =>
            Follow(symbol, drawing.MakeSymbol(symbol.Role), drawn => drawing.SetCharacter(drawn, symbol.Character)),
        PictureElement picture =>
            Follow(picture, drawing.MakePicture(picture.Role), drawn => drawing.SetPicture(drawn, picture.Name)),
        ButtonElement button => DrawButton(button),
        PopUpListElement list => DrawPopUpList(list),
        TextBoxElement box => DrawTextBox(box),
        StripElement strip => DrawStrip(strip),
        _ => throw new ArgumentOutOfRangeException(nameof(element), element, null),
    };

    /// <summary>
    /// The drawn container, with its children drawn and put into it again after each change of the container. Each
    /// child keeps what was drawn for it while it stays in the container.
    /// </summary>
    private TDrawn DrawContainer(ContainerElement container) {
        DrawnChildren<TDrawn> children = new(Draw);
        return Follow(container, drawing.MakeContainer(container.Role, container.Direction, container.Scrolls),
            drawn => drawing.SetChildren(drawn, container.Direction, [
                .. container.Children.Zip(children.Of(container.Children),
                    static (child, drawnChild) => (drawnChild, child.Fills)),
            ]));
    }

    /// <summary>
    /// The drawn button with its drawn content, which is clicked on the press when the button activates on press and
    /// on the release otherwise, activates the button on a click and asks for its context on a context request.
    /// </summary>
    private TDrawn DrawButton(ButtonElement button) {
        TDrawn drawn = drawing.MakeButton(button.Role, Draw(button.Content), button.ActivatesOnPress);
        drawing.OnClick(drawn, button.Activate);
        drawing.OnContextRequest(drawn, button.RequestContext);
        return drawn;
    }

    /// <summary>
    /// A container of the layers <paramref name="button"/> and a pop-up at it that holds the drawn
    /// <paramref name="list"/>, lined up with the edge of the button that the list names. The pop-up is open while the
    /// list is shown, and the list stops being shown when the pop-up closes. The keyboard focus moves to the button
    /// when the list gives it back.
    /// </summary>
    private TDrawn WithPopUp(TDrawn button, PopUpListElement list) {
        TDrawn popUp = Follow(list,
            drawing.MakePopUp(button, Draw(list), list.Alignment, () => list.IsShown = false),
            drawn => drawing.SetOpen(drawn, list.IsShown));
        list.FocusReturned += (_, _) => drawing.RunOnUIThread(button, () => drawing.Focus(button));
        TDrawn layers = drawing.MakeContainer(ElementRole.Plain, ContainerDirection.Layers, false);
        drawing.SetChildren(layers, ContainerDirection.Layers, [(button, false), (popUp, false)]);
        return layers;
    }

    /// <summary>
    /// The drawn box of the pop-up list, with a row for each item of the list, put into it again after each change of
    /// the list. Each item keeps its row while it stays in the list. The keyboard focus moves to the row of
    /// <see cref="PopUpListElement.FocusedRow"/> each time the list moves it there.
    /// </summary>
    private TDrawn DrawPopUpList(PopUpListElement list) {
        DrawnChildren<TDrawn> rows = new(item => Row(list, item));
        TDrawn box = Follow(list, drawing.MakePopUpList(list.Role),
            drawn => drawing.SetRows(drawn, rows.Of(list.Items)));
        list.RowFocused += (_, _) =>
            drawing.RunOnUIThread(box, () => drawing.Focus(rows.Of(list.Items)[list.FocusedRow]));
        return box;
    }

    /// <summary>
    /// A row of <paramref name="list"/> that shows the drawn <paramref name="item"/> and picks the item at its index
    /// in the list on a click.
    /// </summary>
    private TDrawn Row(PopUpListElement list, Element item) {
        TDrawn row = drawing.MakeListRow(Draw(item));
        drawing.OnClick(row, () => list.Pick(Array.IndexOf<Element>([.. list.Items], item)));
        return row;
    }

    /// <summary>
    /// The drawn text box, which shows the box's text and placeholder and hands each edit to the box.
    /// </summary>
    private TDrawn DrawTextBox(TextBoxElement box) {
        TDrawn drawn = Follow(box, drawing.MakeTextBox(box.Role), drawnBox => {
            drawing.SetBoxText(drawnBox, box.Text);
            drawing.SetPlaceholder(drawnBox, box.Placeholder);
        });
        drawing.OnEdit(drawn, box.Edit);
        return drawn;
    }

    /// <summary>
    /// The drawn tab strip of <paramref name="strip"/>, with its drawn leading and trailing content and its drawn
    /// entries, which follow the strip's entries on the UI thread after each change of the strip. A choice of a drawn
    /// entry without the pointer chooses its entry of the strip.
    /// </summary>
    private TDrawn DrawStrip(StripElement strip) {
        TDrawn drawn = drawing.MakeStrip(strip.Strip, Draw(strip.Leading), Draw(strip.Trailing));
        DrawnStripEntries entries = new(drawing, strip, drawn,
            new(content => drawing.MakeStripEntry(Draw(content), () => strip.Choose(content))));
        entries.Show();
        strip.Strip.Changed += (_, _) => drawing.RunOnUIThread(drawn, entries.Show);
        return drawn;
    }

    /// <summary>
    /// Runs <paramref name="show"/> on <paramref name="drawn"/> now, and on the UI thread after each change of
    /// <paramref name="element"/>. Returns <paramref name="drawn"/>.
    /// </summary>
    private TDrawn Follow(Element element, TDrawn drawn, Action<TDrawn> show) {
        show(drawn);
        element.Changed += (_, _) => drawing.RunOnUIThread(drawn, () => show(drawn));
        return drawn;
    }

    /// <summary>
    /// The drawn entries of a drawn tab strip: one for each entry of the strip, in the strip's order, which shows the
    /// entry's drawn content and is marked while it is the selected tab's.
    /// </summary>
    /// <param name="drawing">Makes and sets the framework's objects.</param>
    /// <param name="strip">The strip element whose entries are drawn.</param>
    /// <param name="drawnStrip">What was drawn for <paramref name="strip"/>.</param>
    /// <param name="entries">
    /// Draws an entry around the content of a strip entry, and keeps it while that content stays among the contents.
    /// </param>
    private sealed class DrawnStripEntries(IFrameworkDrawing<TDrawn> drawing, StripElement strip, TDrawn drawnStrip,
        DrawnChildren<TDrawn> entries) {
        /// <summary>
        /// The drawn entries that the drawn strip was last given, in their order.
        /// </summary>
        private IReadOnlyList<TDrawn> _shownEntries = [];

        /// <summary>
        /// Gives the drawn strip a drawn entry for each entry of the strip in the strip's order, when they or their
        /// order differ from those it was last given, and marks each drawn entry that is the selected tab's and
        /// unmarks the others.
        /// </summary>
        public void Show() {
            List<StripEntry> stripEntries = [.. strip.Strip.Entries];
            IReadOnlyList<TDrawn> drawnEntries = entries.Of([.. stripEntries.Select(strip.ContentOf)]);

            if (!drawnEntries.SequenceEqual(_shownEntries)) {
                drawing.SetEntries(drawnStrip, drawnEntries);
                _shownEntries = drawnEntries;
            }

            drawnEntries.Zip(stripEntries).ToList()
                .ForEach(pair => drawing.SetSelected(pair.First, strip.Strip.IsSelected(pair.Second)));
        }
    }
}