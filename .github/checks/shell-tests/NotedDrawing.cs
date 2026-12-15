using Avalonia.Controls;
using PalworldRandomizer.Presentation.Elements;

namespace ShellTests;

/// <summary>
/// The app's drawing, which also notes how the controls it makes and sets hold one another, so that a test can find
/// the control that presentation's <see cref="TreeRenderer{TDrawn}"/> drew for each element of the tree.
/// </summary>
/// <param name="drawing">The app's drawing, which makes and sets the controls.</param>
public sealed class NotedDrawing(IFrameworkDrawing<Control> drawing) : IFrameworkDrawing<Control> {
    /// <summary>
    /// The drawn content of each drawn window, button and row of a pop-up list.
    /// </summary>
    private readonly Dictionary<Control, Control> contents = [];

    /// <summary>
    /// The drawn children last put into each drawn container, and the rows last put into each drawn pop-up list.
    /// </summary>
    private readonly Dictionary<Control, IReadOnlyList<Control>> childrenOf = [];

    /// <summary>
    /// The drawn list that each drawn pop-up holds.
    /// </summary>
    private readonly Dictionary<Control, Control> lists = [];

    /// <summary>
    /// The control last drawn for each element that each drawn tab strip drew.
    /// </summary>
    private readonly Dictionary<Control, Dictionary<Element, Control>> stripParts = [];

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
    public Control MakeWindow(Control content) => Noted(contents, drawing.MakeWindow(content), content);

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
        Noted(contents, drawing.MakeButton(role, content, activatesOnPress), content);

    /// <inheritdoc/>
    public Control MakePopUpList(ElementRole role) => drawing.MakePopUpList(role);

    /// <inheritdoc/>
    public Control MakeListRow(Control content) => Noted(contents, drawing.MakeListRow(content), content);

    /// <inheritdoc/>
    public Control MakePopUp(Control button, Control list, PopUpAlignment alignment, Action closed) =>
        Noted(lists, drawing.MakePopUp(button, list, alignment, closed), list);

    /// <inheritdoc/>
    public Control MakeTextBox(ElementRole role) => drawing.MakeTextBox(role);

    /// <inheritdoc/>
    public Control MakeStrip(StripElement strip, Func<Element, Control> draw) {
        Dictionary<Element, Control> parts = [];
        Control drawn = drawing.MakeStrip(strip, element => parts[element] = draw(element));
        stripParts[drawn] = parts;
        return drawn;
    }

    /// <inheritdoc/>
    public void SetTitle(Control window, string title) => drawing.SetTitle(window, title);

    /// <inheritdoc/>
    public void SetChildren(Control container, ContainerDirection direction,
        IReadOnlyList<(Control Drawn, bool Fills)> children) {
        drawing.SetChildren(container, direction, children);
        childrenOf[container] = [.. children.Select(static child => child.Drawn)];
    }

    /// <inheritdoc/>
    public void SetRows(Control list, IReadOnlyList<Control> rows) {
        drawing.SetRows(list, rows);
        childrenOf[list] = rows;
    }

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
    public void RunOnUiThread(Control drawn, Action action) => drawing.RunOnUiThread(drawn, action);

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
    /// button with a pop-up list is drawn as layers of the button and the pop-up.
    /// </summary>
    private IEnumerable<(Element Element, Control Drawn)> PartsOf(Element element, Control drawn) => element switch {
        WindowElement window => [(window.Content, contents[drawn])],
        ContainerElement container => container.Children.Zip(childrenOf[drawn]),
        ButtonElement { PopUp: { } list } button =>
            [(button.Content, contents[childrenOf[drawn][0]]), (list, lists[childrenOf[drawn][1]])],
        ButtonElement button => [(button.Content, contents[drawn])],
        PopUpListElement list => list.Items.Zip(childrenOf[drawn].Select(row => contents[row])),
        StripElement => stripParts[drawn].Select(static part => (part.Key, part.Value)),
        _ => [],
    };
}