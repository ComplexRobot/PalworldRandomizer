using System.Reflection;
using Avalonia;
using Avalonia.Controls;
using Avalonia.Controls.Chrome;
using Avalonia.Headless;
using Avalonia.Headless.NUnit;
using Avalonia.Input;
using Avalonia.Interactivity;
using Avalonia.LogicalTree;
using Avalonia.Styling;
using Avalonia.VisualTree;
using NUnit.Framework;
using PalworldRandomizer.Presentation.Localization;
using PalworldRandomizer.Views;

namespace ShellTests;

/// <summary>
/// Tests of the frame of the <see cref="MainWindow"/> and of what it gives the <see cref="MainView"/> it holds, which a
/// main view alone, as the browser shows it, does not have. They check what is there, not where it sits.
/// </summary>
public sealed class MainWindowTests {
    /// <summary>
    /// The width of the test window.
    /// </summary>
    private const double WindowWidth = 800;

    /// <summary>
    /// The height of the test window.
    /// </summary>
    private const double WindowHeight = 450;

    /// <summary>
    /// The name of the internal method of <see cref="WindowDrawnDecorations"/> that builds its template, which the
    /// window's host calls for a drawn frame.
    /// </summary>
    private const string ApplyTemplateMethod = "ApplyTemplate";

    /// <summary>
    /// The window extends its content into the title bar with a title bar height, limits the drawn buttons to
    /// minimize, maximize and close, and keeps the title <c>WindowTitle</c>.
    /// </summary>
    [AvaloniaTest]
    public void WindowExtendsItsContentIntoTheTitleBar() {
        MainWindow window = ShowMainWindow(new());
        var texts = (ILocalizedTexts)Application.Current!.Resources[TextExtension.TextsResource]!;
        Assert.That(window.ExtendClientAreaToDecorationsHint, Is.True);
        Assert.That(window.ExtendClientAreaTitleBarHeightHint, Is.GreaterThan(0));
        Assert.That(WindowDrawnDecorations.GetTitleBarDecorations(window), Is.EqualTo(
            TitleBarDecorations.MinimizeButton | TitleBarDecorations.MaximizeButton | TitleBarDecorations.CloseButton));
        Assert.That(window.Title, Is.EqualTo(texts["WindowTitle"]));
    }

    /// <summary>
    /// The window puts the move handle into the main view's window controls, and the handle has no tooltip.
    /// </summary>
    [AvaloniaTest]
    public void HandleSitsInTheMainView() {
        MainView view = new();
        ShowMainWindow(view);
        WindowMoveHandle handle = view.GetVisualDescendants().OfType<WindowMoveHandle>().Single();
        Assert.That(view.WindowControls, Is.SameAs(handle));
        Assert.That(ToolTip.GetTip(handle), Is.Null);
    }

    /// <summary>
    /// A left press on the handle reaches the window's handler, which starts the move and marks the press handled,
    /// and raises no error.
    /// </summary>
    [AvaloniaTest]
    public void PressOnTheHandleStartsTheMove() {
        MainView view = new();
        MainWindow window = ShowMainWindow(view);
        WindowMoveHandle handle = view.GetVisualDescendants().OfType<WindowMoveHandle>().Single();
        Point center = handle.TranslatePoint(new(handle.Bounds.Width / 2, handle.Bounds.Height / 2), window)
            ?? throw new AssertionException("The handle is not in the window.");
        List<PointerPressedEventArgs> presses = [];
        window.AddHandler(InputElement.PointerPressedEvent, (_, pressed) => presses.Add(pressed),
            RoutingStrategies.Bubble, true);
        Assert.DoesNotThrow(() => window.MouseDown(center, MouseButton.Left));
        window.MouseUp(center, MouseButton.Left);
        Assert.That(presses.Single().Source, Is.InstanceOf<Visual>());
        Assert.That(((Visual)presses.Single().Source!).GetSelfAndVisualAncestors(), Does.Contain(handle));
        Assert.That(presses.Single().Handled, Is.True);
    }

    /// <summary>
    /// The window keeps room free for the window buttons in the main view, at the left on macOS and at the right
    /// elsewhere.
    /// </summary>
    [AvaloniaTest]
    public void RoomForTheWindowButtonsIsSet() {
        MainView view = new();
        ShowMainWindow(view);
        Thickness room = view.WindowButtonsRoom;
        Assert.That(OperatingSystem.IsMacOS() ? room.Left : room.Right, Is.GreaterThan(0));
        Assert.That(OperatingSystem.IsMacOS() ? room.Right : room.Left, Is.Zero);
    }

    /// <summary>
    /// The buttons of the frame that Avalonia draws with the window's decorations theme take no keyboard focus. A
    /// headless window gets no drawn frame, so the test gives a decorations element of its own that theme and applies
    /// its template.
    /// </summary>
    [AvaloniaTest]
    public void DrawnWindowButtonsTakeNoFocus() {
        MainWindow window = ShowMainWindow(new());
        DecorationsHost host = new(window.WindowDecorationsTheme);
        TestWindows.Show(host, WindowWidth, WindowHeight);
        typeof(WindowDrawnDecorations)
            .GetMethod(ApplyTemplateMethod, BindingFlags.Instance | BindingFlags.NonPublic)!
            .Invoke(host.Decorations, null);
        List<Button> buttons = [.. host.Decorations.GetLogicalDescendants().OfType<Button>()];
        Assert.That(buttons, Is.Not.Empty);
        Assert.That(buttons.Where(button => button.Focusable).Select(button => button.Name), Is.Empty);
    }

    /// <summary>
    /// A main view shown without the main window, as in the browser, has no window controls, no move handle and no
    /// room for window buttons.
    /// </summary>
    [AvaloniaTest]
    public void MainViewAloneHasNeitherHandleNorRoom() {
        MainView view = new();
        TestWindows.Show(view, WindowWidth, WindowHeight);
        Assert.That(view.WindowControls, Is.Null);
        Assert.That(view.GetVisualDescendants().OfType<WindowMoveHandle>(), Is.Empty);
        Assert.That(view.WindowButtonsRoom, Is.EqualTo(default(Thickness)));
    }

    /// <summary>
    /// Shows a new <see cref="MainWindow"/> of the test size that holds <paramref name="view"/>.
    /// </summary>
    /// <param name="view">The main view the window holds.</param>
    /// <returns>The window, shown.</returns>
    private static MainWindow ShowMainWindow(MainView view) {
        MainWindow window = new() { Content = view, Width = WindowWidth, Height = WindowHeight };
        window.Show();
        return window;
    }

    /// <summary>
    /// A control that holds a <see cref="WindowDrawnDecorations"/> as its logical child, as the window's host does, so
    /// that the decorations and their template take the app's styles once the control is shown.
    /// </summary>
    private sealed class DecorationsHost : Control {
        /// <summary>
        /// Makes the decorations with <paramref name="theme"/> and holds them.
        /// </summary>
        /// <param name="theme">The theme of the decorations, or null for the app's default theme.</param>
        public DecorationsHost(ControlTheme? theme) {
            Decorations = new() { Theme = theme };
            LogicalChildren.Add(Decorations);
        }

        /// <summary>
        /// The decorations this control holds.
        /// </summary>
        public WindowDrawnDecorations Decorations { get; }
    }
}