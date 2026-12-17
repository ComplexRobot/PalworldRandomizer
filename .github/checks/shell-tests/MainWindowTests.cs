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
using PalworldRandomizer.Avalonia;
using PalworldRandomizer.Presentation.ViewModels;

namespace ShellTests;

/// <summary>
/// Tests of the frame of the <see cref="MainWindow"/> and of what it gives the drawn window content it holds, which
/// the content alone, as the browser shows it, does not have. They check what is there, not where it sits.
/// </summary>
public sealed class MainWindowTests {
    /// <summary>
    /// The width of the test window.
    /// </summary>
    private const double _windowWidth = 800;

    /// <summary>
    /// The height of the test window.
    /// </summary>
    private const double _windowHeight = 450;

    /// <summary>
    /// The name of the internal method of <see cref="WindowDrawnDecorations"/> that builds its template, which the
    /// window's host calls for a drawn frame.
    /// </summary>
    private const string _applyTemplateMethod = "ApplyTemplate";

    /// <summary>
    /// A title that the tests give the tree's window.
    /// </summary>
    private const string _otherTitle = "Other title";

    /// <summary>
    /// The window extends its content into the title bar with a title bar height, limits the drawn buttons to
    /// minimize, maximize and close, and keeps the title of the tree's window, <c>WindowTitle</c> at first.
    /// </summary>
    [AvaloniaTest]
    public void WindowExtendsItsContentIntoTheTitleBar() {
        ShownWindow shown = ShowMainWindow();
        Window window = shown.Window;
        Assert.That(window.ExtendClientAreaToDecorationsHint, Is.True);
        Assert.That(window.ExtendClientAreaTitleBarHeightHint, Is.GreaterThan(0));
        Assert.That(WindowDrawnDecorations.GetTitleBarDecorations(window), Is.EqualTo(
            TitleBarDecorations.MinimizeButton | TitleBarDecorations.MaximizeButton | TitleBarDecorations.CloseButton));
        Assert.That(window.Title, Is.EqualTo(shown.Test.Texts["WindowTitle"]));
        shown.Tree.Window.Title = _otherTitle;
        Assert.That(window.Title, Is.EqualTo(_otherTitle));
    }

    /// <summary>
    /// The window puts one move handle over its content, and the handle has no tooltip.
    /// </summary>
    [AvaloniaTest]
    public void HandleSitsInTheWindow() {
        WindowMoveHandle handle = HandleOf(ShowMainWindow());
        Assert.That(ToolTip.GetTip(handle), Is.Null);
    }

    /// <summary>
    /// A left press on the handle reaches the window's handler, which starts the move and marks the press handled,
    /// and raises no error.
    /// </summary>
    [AvaloniaTest]
    public void PressOnTheHandleStartsTheMove() {
        ShownWindow shown = ShowMainWindow();
        Window window = shown.Window;
        WindowMoveHandle handle = HandleOf(shown);
        Point center = shown.BoundsOf(handle).Center;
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
    /// The window keeps room free on the drawn strip for the window buttons, at the left on macOS and at the right
    /// elsewhere, and for the move handle at the right.
    /// </summary>
    [AvaloniaTest]
    public void RoomForTheWindowButtonsIsSet() {
        ShownWindow shown = ShowMainWindow();
        double handleWidth = HandleOf(shown).Bounds.Width;
        Thickness room = shown.Strip.WindowButtonsRoom;
        Assert.That(OperatingSystem.IsMacOS() ? room.Left : room.Right - handleWidth, Is.GreaterThan(0));
        Assert.That(OperatingSystem.IsMacOS() ? room.Right - handleWidth : room.Left, Is.Zero);
    }

    /// <summary>
    /// The buttons of the frame that Avalonia draws with the window's decorations theme take no keyboard focus. A
    /// headless window gets no drawn frame, so the test gives a decorations element of its own that theme and applies
    /// its template.
    /// </summary>
    [AvaloniaTest]
    public void DrawnWindowButtonsTakeNoFocus() {
        Window window = ShowMainWindow().Window;
        DecorationsHost host = new(window.WindowDecorationsTheme);
        TestWindows.Show(host, _windowWidth, _windowHeight);
        typeof(WindowDrawnDecorations)
            .GetMethod(_applyTemplateMethod, BindingFlags.Instance | BindingFlags.NonPublic)!
            .Invoke(host.Decorations, null);
        List<Button> buttons = [.. host.Decorations.GetLogicalDescendants().OfType<Button>()];
        Assert.That(buttons, Is.Not.Empty);
        Assert.That(buttons.Where(button => button.Focusable).Select(button => button.Name), Is.Empty);
    }

    /// <summary>
    /// The drawn content shown without the main window, as in the browser, has no move handle and no room for window
    /// buttons on its strip.
    /// </summary>
    [AvaloniaTest]
    public void ContentAloneHasNeitherHandleNorRoom() {
        var shown = ShownWindow.Alone(EnglishShell(), _windowWidth, _windowHeight);
        Assert.That(shown.Window.GetVisualDescendants().OfType<WindowMoveHandle>(), Is.Empty);
        Assert.That(shown.Strip.WindowButtonsRoom, Is.EqualTo(default(Thickness)));
    }

    /// <summary>
    /// The one move handle in the window of <paramref name="shown"/>.
    /// </summary>
    private static WindowMoveHandle HandleOf(ShownWindow shown) =>
        shown.Window.GetVisualDescendants().OfType<WindowMoveHandle>().Single();

    /// <summary>
    /// Shows the drawn tree of a new English desktop shell in a <see cref="MainWindow"/> of the test size.
    /// </summary>
    private static ShownWindow ShowMainWindow() =>
        ShownWindow.InMainWindow(EnglishShell(), _windowWidth, _windowHeight);

    /// <summary>
    /// A new English desktop shell.
    /// </summary>
    private static TestShell EnglishShell() =>
        TestShell.Create(ShellTestData.English(), ShellTestData.Version, BuildKind.Desktop);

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