using Avalonia;
using Avalonia.Controls;
using Avalonia.Controls.Primitives;
using Avalonia.Headless;
using Avalonia.Input;
using Avalonia.Threading;
using Avalonia.VisualTree;
using PalworldRandomizer.Avalonia;
using PalworldRandomizer.Core.Notifications;
using PalworldRandomizer.Presentation.Elements;
using PalworldRandomizer.Presentation.Elements.Tree;
using PalworldRandomizer.Presentation.Input;
using PalworldRandomizer.Presentation.Strip;
using PalworldRandomizer.Presentation.Symbols;
using PalworldRandomizer.Presentation.ToastDisplay;
using PalworldRandomizer.Presentation.ViewModels;

namespace ShellTests;

/// <summary>
/// The window's tree of a test shell, drawn as the app draws it and shown in a headless window, with the user's acts
/// on it. It finds the control drawn for each element through a <see cref="NotedDrawing"/>.
/// </summary>
public sealed class ShownWindow {
    /// <summary>
    /// The number of steps a drag moves the pointer in.
    /// </summary>
    private const int _dragSteps = 8;

    /// <summary>
    /// The app's drawing, which notes how the drawn controls hold one another.
    /// </summary>
    private readonly NotedDrawing _drawing;

    /// <summary>
    /// What the tree's window was drawn as.
    /// </summary>
    private readonly Control _drawnWindow;

    /// <summary>
    /// Builds the tree of <paramref name="test"/> with a toast list of its own and draws its window as the app does,
    /// with the keys and mouse buttons pressed in the drawn content handed to the shell input with the keys of Windows
    /// and Linux, and the content shown by
    /// <paramref name="showWindow"/>. Shows the result in the window that <paramref name="windowOf"/> returns for it.
    /// </summary>
    private ShownWindow(TestShell test, Func<Control, Control> showWindow, Func<Control, Window> windowOf) {
        Test = test;
        Header = new(test.Shell, test.Texts, Symbols);
        Tree = new(test.Shell, Toasts, test.Texts, Symbols, Header.Strip,
            new PageTree(test.Texts, Symbols).ElementOf);
        _drawing = new(new FrameworkDrawing(content => {
            _ = new ShellInputHandler(content, new ShellInput(test.Shell, [.. Header.PopUpLists, .. Tree.PopUpLists],
                ShortcutSystem.WindowsAndLinux));
            return showWindow(content);
        }));
        _drawnWindow = new TreeRenderer<Control>(_drawing).Draw(Tree.Window);
        Window = windowOf(_drawnWindow);
        Settle();
    }

    /// <summary>
    /// The test shell whose tree is drawn.
    /// </summary>
    public TestShell Test { get; }

    /// <summary>
    /// The shell whose tree is drawn.
    /// </summary>
    public ShellViewModel Shell => Test.Shell;

    /// <summary>
    /// The character of each symbol of the tree.
    /// </summary>
    public SymbolCharacters Symbols { get; } = new();

    /// <summary>
    /// The toasts that the tree lays over the page.
    /// </summary>
    public ToastList Toasts { get; } = new(new Notifier());

    /// <summary>
    /// The header of the tree, with the tab strip.
    /// </summary>
    public HeaderTree Header { get; }

    /// <summary>
    /// The window's tree.
    /// </summary>
    public WindowTree Tree { get; }

    /// <summary>
    /// The drawn content of the tree's window.
    /// </summary>
    public Control Content => Drawn<Control>(Tree.Window.Content);

    /// <summary>
    /// The window that shows the drawn content.
    /// </summary>
    public Window Window { get; }

    /// <summary>
    /// The drawn tab strip.
    /// </summary>
    public StripView Strip => Drawn<StripView>(Header.Strip);

    /// <summary>
    /// The title row: the grid symbol, the selected tab's title, the version and the word for the kind of build.
    /// </summary>
    public ContainerElement TitleRow => (ContainerElement)Parts.Children[1];

    /// <summary>
    /// The back and forward buttons above the page slot.
    /// </summary>
    public ContainerElement HistoryButtons => (ContainerElement)PageColumn.Children[0];

    /// <summary>
    /// The space that holds the element of the shown page.
    /// </summary>
    public ContainerElement PageSlot => (ContainerElement)PageColumn.Children[1];

    /// <summary>
    /// The toasts, laid over the page.
    /// </summary>
    public ContainerElement ToastStack => (ContainerElement)PageArea.Children[1];

    /// <summary>
    /// The status bar at the bottom.
    /// </summary>
    public Element StatusBar => Parts.Children[3];

    /// <summary>
    /// The entries of the strip as drawn, the plus last, in the order of their places on screen: row by row from the
    /// top, and from the left within a row.
    /// </summary>
    public List<StripEntryView> Entries => [.. Content.GetVisualDescendants().OfType<StripEntryView>()
        .OrderBy(entry => BoundsOf(entry).Top)
        .ThenBy(entry => BoundsOf(entry).Left)];

    /// <summary>
    /// The plus after the last entry.
    /// </summary>
    public StripEntryView Plus => Entries.Single(entry => StripEntryOf(entry).Kind == StripEntryKind.Plus);

    /// <summary>
    /// The window's content: the header, the title row, the page area and the status bar.
    /// </summary>
    private ContainerElement Parts => (ContainerElement)Tree.Window.Content;

    /// <summary>
    /// The page area: the page column, with the toast stack laid over it.
    /// </summary>
    private ContainerElement PageArea => (ContainerElement)Parts.Children[2];

    /// <summary>
    /// The column of the history buttons above the page slot.
    /// </summary>
    private ContainerElement PageColumn => (ContainerElement)PageArea.Children[0];

    /// <summary>
    /// Shows the drawn tree of <paramref name="test"/> alone in a test window of the given size, as the browser shows
    /// it.
    /// </summary>
    public static ShownWindow Alone(TestShell test, double width, double height) =>
        new(test, static content => content, drawn => TestWindows.Show(drawn, width, height));

    /// <summary>
    /// Shows the drawn tree of <paramref name="test"/> in a <see cref="MainWindow"/> of the given size, as on desktop.
    /// </summary>
    public static ShownWindow InMainWindow(TestShell test, double width, double height) =>
        new(test, content => {
            MainWindow main = new() { Width = width, Height = height };
            main.ShowContent(content);
            return main;
        }, static drawn => {
            var main = (Window)drawn;
            main.Show();
            return main;
        });

    /// <summary>
    /// The entry of the strip that the drawn strip entry <paramref name="entry"/> shows: the one whose content was
    /// drawn as the content of <paramref name="entry"/>.
    /// </summary>
    public StripEntry StripEntryOf(StripEntryView entry) {
        IReadOnlyDictionary<Element, Control> map = _drawing.Map(Tree.Window, _drawnWindow);
        return Header.Strip.Strip.Entries
            .Single(stripEntry => map[Header.Strip.ContentOf(stripEntry)] == entry.Content);
    }

    /// <summary>
    /// What the drawn strip entry <paramref name="entry"/> stands for: the shell's tab or Undo item, or for the plus
    /// its entry of the strip.
    /// </summary>
    public object EntryOf(StripEntryView entry) {
        StripEntry stripEntry = StripEntryOf(entry);
        return stripEntry.Tab ?? (object?)stripEntry.ClosedTab ?? stripEntry;
    }

    /// <summary>
    /// The control last drawn for <paramref name="element"/>.
    /// </summary>
    public T Drawn<T>(Element element) where T : Control => (T)_drawing.Map(Tree.Window, _drawnWindow)[element];

    /// <summary>
    /// The text block of the drawn <paramref name="element"/>.
    /// </summary>
    public TextBlock TextOf(TextElement element) => (TextBlock)Drawn<Border>(element).Child!;

    /// <summary>
    /// The button drawn for <paramref name="element"/>, without the pop-up of its list.
    /// </summary>
    public Button ButtonOf(ButtonElement element) => (Button)Drawn<Control>(element.Content).Parent!;

    /// <summary>
    /// The pop-up that holds the drawn list of <paramref name="element"/>.
    /// </summary>
    public Popup PopUpOf(ButtonElement element) => (Popup)Drawn<Control>(element.PopUp!).Parent!;

    /// <summary>
    /// The row button of a pop-up list that shows the drawn <paramref name="item"/>.
    /// </summary>
    public Button RowOf(Element item) => (Button)Drawn<Control>(item).Parent!;

    /// <summary>
    /// The drawn strip entry of the shell's entry <paramref name="entry"/>.
    /// </summary>
    public StripEntryView EntryFor(object entry) => Entries.Single(drawnEntry => EntryOf(drawnEntry) == entry);

    /// <summary>
    /// The bounds of <paramref name="control"/> in the window's coordinates.
    /// </summary>
    public Rect BoundsOf(Visual control) =>
        new(control.TranslatePoint(default, Window) ?? throw new InvalidOperationException(), control.Bounds.Size);

    /// <summary>
    /// Presses and releases <paramref name="button"/> of the mouse over the middle of <paramref name="control"/>, in
    /// the top level that holds the control, and lets the window settle.
    /// </summary>
    public void Click(Control control, MouseButton button = MouseButton.Left) {
        TestInput.Click(control, button);
        Settle();
    }

    /// <summary>
    /// Clicks the left mouse button twice at <paramref name="point"/> of the window.
    /// </summary>
    public void DoubleClickAt(Point point) {
        Window.MouseDown(point, MouseButton.Left);
        Window.MouseUp(point, MouseButton.Left);
        Window.MouseDown(point, MouseButton.Left);
        Window.MouseUp(point, MouseButton.Left);
        Settle();
    }

    /// <summary>
    /// Presses the left mouse button over the middle of <paramref name="control"/>, moves the pointer in steps to
    /// <paramref name="target"/> of the window with the button held, and releases it there.
    /// </summary>
    public void Drag(Visual control, Point target) {
        Point start = BoundsOf(control).Center;
        Window.MouseDown(start, MouseButton.Left);
        Enumerable.Range(1, _dragSteps).ToList().ForEach(step => {
            Window.MouseMove(start + (target - start) * step / _dragSteps, RawInputModifiers.LeftMouseButton);
            Settle();
        });
        Window.MouseUp(target, MouseButton.Left);
        Settle();
    }

    /// <summary>
    /// Runs the queued work of the user interface thread and lays the window out.
    /// </summary>
    public void Settle() {
        Dispatcher.UIThread.RunJobs();
        Window.UpdateLayout();
        Dispatcher.UIThread.RunJobs();
    }
}