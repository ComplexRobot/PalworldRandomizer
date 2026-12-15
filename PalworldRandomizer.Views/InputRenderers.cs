using Avalonia.Controls;
using Avalonia.Controls.Primitives;
using Avalonia.Controls.Templates;
using Avalonia.Threading;
using PalworldRandomizer.Presentation.Elements;

namespace PalworldRandomizer.Views;

/// <summary>
/// The drawing functions of the elements that take input: the button with its pop-up list, the pop-up list, the text
/// box and the tab strip. Each takes the element and a function that draws a child element, and keeps the values of
/// its own kind in step with the element on the UI thread. The looks of the buttons' roles are in
/// <see cref="InputRoles"/>.
/// </summary>
public static class InputRenderers {
    /// <summary>
    /// Puts the drawing function of each kind of element that takes input into <paramref name="table"/>, which holds a
    /// function by type of element that draws an element of that type with the function that draws a child element.
    /// </summary>
    public static void Register(IDictionary<Type, Func<Element, Func<Element, Control>, Control>> table) {
        Add<ButtonElement>(table, DrawButton);
        Add<PopUpListElement>(table, DrawPopUpList);
        Add<TextBoxElement>(table, static (box, _) => DrawTextBox(box));
        Add<StripElement>(table, DrawStrip);
    }

    /// <summary>
    /// Puts <paramref name="draw"/> into <paramref name="table"/> as the drawing function of the elements of the type
    /// <typeparamref name="TElement"/>.
    /// </summary>
    private static void Add<TElement>(IDictionary<Type, Func<Element, Func<Element, Control>, Control>> table,
        Func<TElement, Func<Element, Control>, Control> draw) where TElement : Element =>
        table[typeof(TElement)] = (element, drawChild) => draw((TElement)element, drawChild);

    /// <summary>
    /// A button in the look of the button's role that shows the drawn content, activates the button on a click, or on
    /// the press when the button activates on press, and asks for its context on a context request, such as a
    /// right-click. A button with a pop-up list comes with the list, which opens under it while the list is shown.
    /// </summary>
    private static Control DrawButton(ButtonElement button, Func<Element, Control> drawChild) {
        Button drawn = new() {
            Content = drawChild(button.Content),
            ClickMode = button.ActivatesOnPress ? ClickMode.Press : ClickMode.Release,
        };
        InputRoles.Apply(drawn, button.Role);
        drawn.Click += (_, _) => button.Activate();
        drawn.ContextRequested += (_, request) => {
            button.RequestContext();
            request.Handled = true;
        };
        return button.PopUp is { } popUp ? WithPopUp(drawn, popUp, drawChild(popUp)) : drawn;
    }

    /// <summary>
    /// A panel with <paramref name="drawn"/> and a pop-up under it that holds <paramref name="list"/>, the drawn
    /// <paramref name="popUp"/>. The pop-up is open while the list is shown, and the list stops being shown when the
    /// pop-up closes for another reason, such as a click outside it.
    /// </summary>
    private static Panel WithPopUp(Button drawn, PopUpListElement popUp, Control list) {
        Popup host = new() {
            Child = list,
            PlacementTarget = drawn,
            Placement = PlacementMode.BottomEdgeAlignedLeft,
            IsLightDismissEnabled = true,
        };
        host.Closed += (_, _) => popUp.IsShown = false;
        KeepInStep(popUp, () => host.IsOpen = popUp.IsShown);
        return new() { Children = { drawn, host } };
    }

    /// <summary>
    /// The theme's box of a flyout around a row button for each drawn item of the list, one under another, which
    /// picks that item on a click. The box scrolls the rows when they do not fit, and draws them again when the list's
    /// items change.
    /// </summary>
    private static FlyoutPresenter DrawPopUpList(PopUpListElement list, Func<Element, Control> drawChild) {
        ItemsControl rows = new();
        rows.ItemTemplate = new FuncDataTemplate<Element>((item, _) => Row(list, rows, item, drawChild));
        KeepInStep(list, () => rows.ItemsSource = list.Items);
        return new() { Content = rows };
    }

    /// <summary>
    /// A row button of <paramref name="rows"/> that shows <paramref name="item"/> as <paramref name="drawChild"/>
    /// draws it, and picks the item at its index in <paramref name="list"/> on a click.
    /// </summary>
    private static Button Row(PopUpListElement list, ItemsControl rows, Element item,
        Func<Element, Control> drawChild) {
        Button row = new() { Content = drawChild(item) };
        InputRoles.ApplyListRow(row);
        row.Click += (_, _) => list.Pick(rows.ItemsView.IndexOf(item));
        return row;
    }

    /// <summary>
    /// A text box that shows the box's text, and the box's placeholder while the text is empty, and hands each edit to
    /// the box.
    /// </summary>
    private static TextBox DrawTextBox(TextBoxElement box) {
        TextBox drawn = new();
        KeepInStep(box, () => {
            drawn.Text = box.Text;
            drawn.PlaceholderText = box.Placeholder;
        });
        drawn.TextChanged += (_, _) => box.Edit(drawn.Text ?? "");
        return drawn;
    }

    /// <summary>
    /// The tab strip of <paramref name="strip"/>, with the contents that <paramref name="drawChild"/> draws.
    /// </summary>
    private static StripView DrawStrip(StripElement strip, Func<Element, Control> drawChild) {
        StripView drawn = new();
        drawn.Show(strip, drawChild);
        return drawn;
    }

    /// <summary>
    /// Runs <paramref name="show"/> now, and on the UI thread after each change of <paramref name="element"/>.
    /// </summary>
    private static void KeepInStep(Element element, Action show) {
        show();
        element.Changed += (_, _) => Dispatcher.UIThread.Invoke(show);
    }
}