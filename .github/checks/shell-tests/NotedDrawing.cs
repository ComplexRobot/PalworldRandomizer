using Avalonia.Controls;
using PalworldRandomizer.Presentation.Elements;
using PalworldRandomizer.Presentation.Strip;

namespace ShellTests;

/// <summary>
/// The app's drawing, which also notes how the controls it makes and sets hold one another, so that a test can find
/// the control that presentation's <see cref="TreeRenderer{TDrawn}"/> drew for each element of the tree.
/// </summary>
/// <param name="drawing">The app's drawing, which makes and sets the controls.</param>
public sealed class NotedDrawing(IFrameworkDrawing<Control> drawing) : IFrameworkDrawing<Control> {
    /// <summary>
    /// The drawn content of each drawn window, button, row of a pop-up list and entry of a tab strip.
    /// </summary>
    private readonly Dictionary<Control, Control> _contents = [];

    /// <summary>
    /// The drawn children last put into each drawn container, and the rows last put into each drawn pop-up list.
    /// </summary>
    private readonly Dictionary<Control, IReadOnlyList<Control>> _childrenOf = [];

    /// <summary>
    /// The drawn list that each drawn pop-up holds.
    /// </summary>
    private readonly Dictionary<Control, Control> _lists = [];

    /// <summary>
    /// The drawn leading and trailing content of each drawn tab strip.
    /// </summary>
    private readonly Dictionary<Control, (Control Leading, Control Trailing)> _stripEnds = [];

    /// <summary>
    /// The control drawn for each element of the tree whose root is <paramref name="root"/>, drawn as
    /// <paramref name="drawn"/>, as the controls hold one another now.
    /// </summary>
    public IReadOnlyDictionary<Element, Control> Map(Element root, Control drawn) {
        Dictionary<Element, Control> map = [];
        Note(root, drawn, map);
        return map;
    }

    /// <inheritdoc/>
    public Control MakeWindow(Control content) => Noted(_contents, drawing.MakeWindow(content), content);

    /// <inheritdoc/>
    public Control MakeContainer(ElementRole role, ContainerDirection direction, bool scrolls) =>
        drawing.MakeContainer(role, direction, scrolls);

    /// <inheritdoc/>
    public Control MakeText(ElementRole role) => drawing.MakeText(role);

    /// <inheritdoc/>
    public Control MakeSymbol(ElementRole role) => drawing.MakeSymbol(role);

    /// <inheritdoc/>
    public Control MakePicture(ElementRole role) => drawing.MakePicture(role);

    /// <inheritdoc/>
    public Control MakeButton(ElementRole role, Control content, bool activatesOnPress) =>
        Noted(_contents, drawing.MakeButton(role, content, activatesOnPress), content);

    /// <inheritdoc/>
    public Control MakePopUpList(ElementRole role) => drawing.MakePopUpList(role);

    /// <inheritdoc/>
    public Control MakeListRow(Control content) => Noted(_contents, drawing.MakeListRow(content), content);

    /// <inheritdoc/>
    public Control MakePopUp(Control button, Control list, PopUpAlignment alignment, Action closed) =>
        Noted(_lists, drawing.MakePopUp(button, list, alignment, closed), list);

    /// <inheritdoc/>
    public Control MakeTextBox(ElementRole role) => drawing.MakeTextBox(role);

    /// <inheritdoc/>
    public Control MakeStrip(ITabStrip strip, Control leading, Control trailing) {
        Control drawn = drawing.MakeStrip(strip, leading, trailing);
        _stripEnds[drawn] = (leading, trailing);
        return drawn;
    }

    /// <inheritdoc/>
    public Control MakeStripEntry(Control content, Action choose) =>
        Noted(_contents, drawing.MakeStripEntry(content, choose), content);

    /// <inheritdoc/>
    public void SetTitle(Control window, string title) => drawing.SetTitle(window, title);

    /// <inheritdoc/>
    public void SetChildren(Control container, ContainerDirection direction,
        IReadOnlyList<(Control Drawn, bool Fills)> children) {
        drawing.SetChildren(container, direction, children);
        _childrenOf[container] = [.. children.Select(static child => child.Drawn)];
    }

    /// <inheritdoc/>
    public void SetRows(Control list, IReadOnlyList<Control> rows) {
        drawing.SetRows(list, rows);
        _childrenOf[list] = rows;
    }

    /// <inheritdoc/>
    public void SetEntries(Control strip, IReadOnlyList<Control> entries) {
        drawing.SetEntries(strip, entries);
        _childrenOf[strip] = entries;
    }

    /// <inheritdoc/>
    public void SetSelected(Control entry, bool selected) => drawing.SetSelected(entry, selected);

    /// <inheritdoc/>
    public void SetText(Control drawn, string text) => drawing.SetText(drawn, text);

    /// <inheritdoc/>
    public void SetCharacter(Control drawn, string character) => drawing.SetCharacter(drawn, character);

    /// <inheritdoc/>
    public void SetPicture(Control drawn, string name) => drawing.SetPicture(drawn, name);

    /// <inheritdoc/>
    public void SetBoxText(Control drawn, string text) => drawing.SetBoxText(drawn, text);

    /// <inheritdoc/>
    public void SetPlaceholder(Control drawn, string placeholder) => drawing.SetPlaceholder(drawn, placeholder);

    /// <inheritdoc/>
    public void SetAccessibleName(Control drawn, string name) => drawing.SetAccessibleName(drawn, name);

    /// <inheritdoc/>
    public void SetOpen(Control popUp, bool open) => drawing.SetOpen(popUp, open);

    /// <inheritdoc/>
    public void SetShown(Control drawn, ElementRole role, bool shown) => drawing.SetShown(drawn, role, shown);

    /// <inheritdoc/>
    public void SetEnabled(Control drawn, bool enabled) => drawing.SetEnabled(drawn, enabled);

    /// <inheritdoc/>
    public void OnClick(Control button, Action click) => drawing.OnClick(button, click);

    /// <inheritdoc/>
    public void OnContextRequest(Control button, Action request) => drawing.OnContextRequest(button, request);

    /// <inheritdoc/>
    public void OnEdit(Control box, Action<string> edit) => drawing.OnEdit(box, edit);

    /// <inheritdoc/>
    public void RunOnUIThread(Control drawn, Action action) => drawing.RunOnUIThread(drawn, action);

    /// <inheritdoc/>
    public void Focus(Control drawn) => drawing.Focus(drawn);

    /// <summary>
    /// Notes <paramref name="part"/> as the part of <paramref name="drawn"/> in <paramref name="parts"/> and returns
    /// <paramref name="drawn"/>.
    /// </summary>
    private static Control Noted(Dictionary<Control, Control> parts, Control drawn, Control part) {
        parts[drawn] = part;
        return drawn;
    }

    /// <summary>
    /// Puts <paramref name="drawn"/> into <paramref name="map"/> as the control of <paramref name="element"/>, and the
    /// controls of the elements below it.
    /// </summary>
    private void Note(Element element, Control drawn, Dictionary<Element, Control> map) {
        map[element] = drawn;
        PartsOf(element, drawn).ToList().ForEach(part => Note(part.Element, part.Drawn, map));
    }

    /// <summary>
    /// Each element right below <paramref name="element"/>, drawn as <paramref name="drawn"/>, with its control. A
    /// button with a pop-up list is drawn as layers of the button and the pop-up, and a tab strip has its two ends and
    /// the content of each of its entries, in the order of its drawn entries, below it.
    /// </summary>
    private IEnumerable<(Element Element, Control Drawn)> PartsOf(Element element, Control drawn) => element switch {
        WindowElement window => [(window.Content, _contents[drawn])],
        ContainerElement container => container.Children.Zip(_childrenOf[drawn]),
        ButtonElement { PopUp: { } list } button =>
            [(button.Content, _contents[_childrenOf[drawn][0]]), (list, _lists[_childrenOf[drawn][1]])],
        ButtonElement button => [(button.Content, _contents[drawn])],
        PopUpListElement list => list.Items.Zip(_childrenOf[drawn].Select(row => _contents[row])),
        StripElement strip => [
            (strip.Leading, _stripEnds[drawn].Leading),
            (strip.Trailing, _stripEnds[drawn].Trailing),
            .. strip.Strip.Entries.Select(strip.ContentOf).Zip(_childrenOf[drawn].Select(entry => _contents[entry])),
        ],
        _ => [],
    };
}