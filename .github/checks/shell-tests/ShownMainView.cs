using Avalonia;
using Avalonia.Controls;
using Avalonia.Headless;
using Avalonia.Input;
using Avalonia.Threading;
using Avalonia.VisualTree;
using PalworldRandomizer.Presentation.Strip;
using PalworldRandomizer.Presentation.ViewModels;
using PalworldRandomizer.Views;

namespace ShellTests;

/// <summary>
/// A main view of a test shell, shown in a headless window, with the user's acts on it.
/// </summary>
public sealed class ShownMainView {
    /// <summary>
    /// The number of steps a drag moves the pointer in.
    /// </summary>
    private const int DragSteps = 8;

    /// <summary>
    /// Shows a main view of <paramref name="test"/> in <paramref name="window"/>.
    /// </summary>
    private ShownMainView(TestShell test, Window window) {
        Test = test;
        Window = window;
        View = (MainView)window.Content!;
        Settle();
    }

    /// <summary>
    /// The test shell that the main view shows.
    /// </summary>
    public TestShell Test { get; }

    /// <summary>
    /// The shell that the main view shows.
    /// </summary>
    public ShellViewModel Shell => Test.Shell;

    /// <summary>
    /// The main view.
    /// </summary>
    public MainView View { get; }

    /// <summary>
    /// The window that holds the main view.
    /// </summary>
    public Window Window { get; }

    /// <summary>
    /// The entries of the strip as drawn, the plus last, in the order of their places on screen: row by row from the
    /// top, and from the left within a row.
    /// </summary>
    public List<StripEntryView> Entries => [.. View.GetVisualDescendants().OfType<StripEntryView>()
        .OrderBy(entry => BoundsOf(entry).Top)
        .ThenBy(entry => BoundsOf(entry).Left)];

    /// <summary>
    /// The plus after the last entry.
    /// </summary>
    public StripEntryView Plus => Entries.Single(entry => entry.Entry.Kind == StripEntryKind.Plus);

    /// <summary>
    /// Shows a main view of <paramref name="test"/> alone in a test window of the given size, as the browser shows it.
    /// </summary>
    public static ShownMainView Alone(TestShell test, double width, double height) =>
        new(test, TestWindows.Show(new MainView { DataContext = test.Shell }, width, height));

    /// <summary>
    /// Shows a main view of <paramref name="test"/> in a <see cref="MainWindow"/> of the given size, as on desktop.
    /// </summary>
    public static ShownMainView InMainWindow(TestShell test, double width, double height) {
        MainWindow window = new() {
            Content = new MainView { DataContext = test.Shell },
            Width = width,
            Height = height,
        };
        window.Show();
        return new(test, window);
    }

    /// <summary>
    /// What the strip entry <paramref name="entry"/> stands for: the shell's tab or Undo item, or for the plus its
    /// entry of the strip.
    /// </summary>
    public static object EntryOf(StripEntryView entry) =>
        entry.Entry.Tab ?? (object?)entry.Entry.ClosedTab ?? entry.Entry;

    /// <summary>
    /// The drawn strip entry of the shell's entry <paramref name="entry"/>.
    /// </summary>
    public StripEntryView EntryFor(object entry) => Entries.Single(drawn => EntryOf(drawn) == entry);

    /// <summary>
    /// The bounds of <paramref name="control"/> in the window's coordinates.
    /// </summary>
    public Rect BoundsOf(Visual control) =>
        new(control.TranslatePoint(default, Window) ?? throw new InvalidOperationException(), control.Bounds.Size);

    /// <summary>
    /// The control named <paramref name="name"/> in the main view's markup.
    /// </summary>
    public T Named<T>(string name) where T : Control => View.FindControl<T>(name)!;

    /// <summary>
    /// Presses and releases <paramref name="button"/> of the mouse over the middle of <paramref name="control"/>.
    /// </summary>
    public void Click(Visual control, MouseButton button = MouseButton.Left) =>
        ClickAt(BoundsOf(control).Center, button);

    /// <summary>
    /// Presses and releases <paramref name="button"/> of the mouse at <paramref name="point"/> of the window.
    /// </summary>
    public void ClickAt(Point point, MouseButton button = MouseButton.Left) {
        Window.MouseDown(point, button);
        Window.MouseUp(point, button);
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
        Enumerable.Range(1, DragSteps).ToList().ForEach(step => {
            Window.MouseMove(start + (target - start) * step / DragSteps, RawInputModifiers.LeftMouseButton);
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