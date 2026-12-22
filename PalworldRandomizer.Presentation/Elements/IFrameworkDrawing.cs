using PalworldRandomizer.Presentation.Strip;

namespace PalworldRandomizer.Presentation.Elements;

/// <summary>
/// What a UI framework supplies so that <see cref="TreeRenderer{TDrawn}"/> can draw the window's tree: it makes a drawn
/// object for each kind of element in the look of the element's role, sets the values that elements carry on drawn
/// objects, passes on the input that its drawn objects report and runs work on its UI thread.
/// </summary>
/// <typeparam name="TDrawn">The framework's type of a drawn object.</typeparam>
public interface IFrameworkDrawing<TDrawn> where TDrawn : class {
    /// <summary>
    /// Makes a window that shows <paramref name="content"/>.
    /// </summary>
    TDrawn MakeWindow(TDrawn content);

    /// <summary>
    /// Makes a container in the look of <paramref name="role"/> that puts its children in
    /// <paramref name="direction"/>, and that scrolls along that direction when <paramref name="scrolls"/> is true.
    /// </summary>
    TDrawn MakeContainer(ElementRole role, ContainerDirection direction, bool scrolls);

    /// <summary>
    /// Makes a text in the look of <paramref name="role"/>.
    /// </summary>
    TDrawn MakeText(ElementRole role);

    /// <summary>
    /// Makes a symbol in the look of <paramref name="role"/>.
    /// </summary>
    TDrawn MakeSymbol(ElementRole role);

    /// <summary>
    /// Makes a picture in the look of <paramref name="role"/>.
    /// </summary>
    TDrawn MakePicture(ElementRole role);

    /// <summary>
    /// Makes a button in the look of <paramref name="role"/> that shows <paramref name="content"/>. The button is
    /// clicked when the pointer presses it if <paramref name="activatesOnPress"/> is true, and when the pointer
    /// releases it otherwise.
    /// </summary>
    TDrawn MakeButton(ElementRole role, TDrawn content, bool activatesOnPress);

    /// <summary>
    /// Makes the box of a pop-up list in the look of <paramref name="role"/>, which shows its rows one under another.
    /// </summary>
    TDrawn MakePopUpList(ElementRole role);

    /// <summary>
    /// Makes a row of a pop-up list that shows <paramref name="content"/> and reports a click as a button does.
    /// </summary>
    TDrawn MakeListRow(TDrawn content);

    /// <summary>
    /// Makes a pop-up that opens under <paramref name="button"/>, lined up with the edge of the button that
    /// <paramref name="alignment"/> names, and holds <paramref name="list"/>. Runs <paramref name="closed"/> each time
    /// the pop-up closes, also when the framework closes it on its own.
    /// </summary>
    TDrawn MakePopUp(TDrawn button, TDrawn list, PopUpAlignment alignment, Action closed);

    /// <summary>
    /// Makes a text box in the look of <paramref name="role"/>.
    /// </summary>
    TDrawn MakeTextBox(ElementRole role);

    /// <summary>
    /// Makes the tab strip of <paramref name="strip"/>, which shows <paramref name="leading"/> before the first tab and
    /// <paramref name="trailing"/> at the right end of the first row, hands the strip what it measures and the
    /// pointer's presses, moves and releases, and puts the entries of <see cref="SetEntries"/> at the strip's places.
    /// </summary>
    TDrawn MakeStrip(ITabStrip strip, TDrawn leading, TDrawn trailing);

    /// <summary>
    /// Makes an entry of a tab strip that shows <paramref name="content"/>, and runs <paramref name="choose"/> each
    /// time the user chooses the entry without the pointer, by the keyboard or by assistive technology. The pointer's
    /// presses on the entry go to the strip.
    /// </summary>
    TDrawn MakeStripEntry(TDrawn content, Action choose);

    /// <summary>
    /// Sets the title of <paramref name="window"/> to <paramref name="title"/>.
    /// </summary>
    void SetTitle(TDrawn window, string title);

    /// <summary>
    /// Puts <paramref name="children"/> into <paramref name="container"/> in <paramref name="direction"/>, in their
    /// order and in place of its children before. A child that fills takes the free space of the container.
    /// </summary>
    void SetChildren(TDrawn container, ContainerDirection direction,
        IReadOnlyList<(TDrawn Drawn, bool Fills)> children);

    /// <summary>
    /// Puts <paramref name="rows"/> into <paramref name="list"/>, in their order and in place of its rows before.
    /// </summary>
    void SetRows(TDrawn list, IReadOnlyList<TDrawn> rows);

    /// <summary>
    /// Puts <paramref name="entries"/>, made by <see cref="MakeStripEntry"/>, into <paramref name="strip"/>, a drawn
    /// tab strip, in the order of the strip's entries and in place of its entries before.
    /// </summary>
    void SetEntries(TDrawn strip, IReadOnlyList<TDrawn> entries);

    /// <summary>
    /// Marks <paramref name="entry"/>, a drawn entry of a tab strip, as the entry of the selected tab when
    /// <paramref name="selected"/> is true, and unmarks it otherwise.
    /// </summary>
    void SetSelected(TDrawn entry, bool selected);

    /// <summary>
    /// Sets the text that <paramref name="drawn"/>, a drawn text, shows to <paramref name="text"/>.
    /// </summary>
    void SetText(TDrawn drawn, string text);

    /// <summary>
    /// Sets the character that <paramref name="drawn"/>, a drawn symbol, shows to <paramref name="character"/>.
    /// </summary>
    void SetCharacter(TDrawn drawn, string character);

    /// <summary>
    /// Sets the picture that <paramref name="drawn"/>, a drawn picture, shows to the one that <paramref name="name"/>
    /// names.
    /// </summary>
    void SetPicture(TDrawn drawn, string name);

    /// <summary>
    /// Sets the text in <paramref name="drawn"/>, a drawn text box, to <paramref name="text"/>.
    /// </summary>
    void SetBoxText(TDrawn drawn, string text);

    /// <summary>
    /// Sets the text that <paramref name="drawn"/>, a drawn text box, shows while it is empty to
    /// <paramref name="placeholder"/>.
    /// </summary>
    void SetPlaceholder(TDrawn drawn, string placeholder);

    /// <summary>
    /// Sets the name by which assistive technology calls <paramref name="drawn"/> to <paramref name="name"/>.
    /// </summary>
    void SetAccessibleName(TDrawn drawn, string name);

    /// <summary>
    /// Opens <paramref name="popUp"/> when <paramref name="open"/> is true and closes it otherwise.
    /// </summary>
    void SetOpen(TDrawn popUp, bool open);

    /// <summary>
    /// Shows <paramref name="drawn"/>, drawn for an element with <paramref name="role"/>, when
    /// <paramref name="shown"/> is true and hides it in the way of that role otherwise.
    /// </summary>
    void SetShown(TDrawn drawn, ElementRole role, bool shown);

    /// <summary>
    /// Lets <paramref name="drawn"/> take input when <paramref name="enabled"/> is true and not otherwise.
    /// </summary>
    void SetEnabled(TDrawn drawn, bool enabled);

    /// <summary>
    /// Runs <paramref name="click"/> each time <paramref name="button"/> is clicked.
    /// </summary>
    void OnClick(TDrawn button, Action click);

    /// <summary>
    /// Runs <paramref name="request"/> each time the context of <paramref name="button"/> is asked for, such as by a
    /// right-click.
    /// </summary>
    void OnContextRequest(TDrawn button, Action request);

    /// <summary>
    /// Runs <paramref name="edit"/> with the new text each time the text in <paramref name="box"/> changes.
    /// </summary>
    void OnEdit(TDrawn box, Action<string> edit);

    /// <summary>
    /// Runs <paramref name="action"/> on the UI thread of <paramref name="drawn"/>.
    /// </summary>
    void RunOnUIThread(TDrawn drawn, Action action);

    /// <summary>
    /// Moves the keyboard focus to <paramref name="drawn"/>.
    /// </summary>
    void Focus(TDrawn drawn);
}