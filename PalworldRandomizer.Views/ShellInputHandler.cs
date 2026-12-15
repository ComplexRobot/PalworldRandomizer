using System.Windows.Input;
using Avalonia.Controls;
using Avalonia.Input;
using Avalonia.Interactivity;
using PalworldRandomizer.Presentation.ViewModels;

namespace PalworldRandomizer.Views;

/// <summary>
/// Turns the shell's keys and the back and forward buttons of the mouse into the commands of an
/// <see cref="IShellViewModel"/> and of the history of its selected tab's page. It listens on the top level that holds
/// a control, in the tunnel phase, so that a key acts wherever the focus is, also when nothing has it, and before the
/// focused control sees it. It marks only what it acted on as handled, so that nothing else acts on it, and swallows
/// the text input that a platform raises after a shortcut it acted on, so that no focused text box takes its
/// character. A key or mouse button whose command cannot run passes on unhandled. It leaves
/// <see cref="TopLevel.BackRequested"/> alone.
/// </summary>
public sealed class ShellInputHandler {
    /// <summary>
    /// The number of the first tab that a key with Ctrl selects.
    /// </summary>
    private const int FirstTabNumber = 1;

    /// <summary>
    /// How many tabs a key with Ctrl selects by number.
    /// </summary>
    private const int TabNumberCount = 9;

    /// <summary>
    /// The shell the commands act on.
    /// </summary>
    private readonly IShellViewModel shell;

    /// <summary>
    /// The keys the handler takes, each with the command it runs.
    /// </summary>
    private readonly IReadOnlyList<Shortcut> shortcuts;

    /// <summary>
    /// The mouse buttons the handler takes, by the change of the pointer they make, each with the command it runs.
    /// </summary>
    private readonly IReadOnlyDictionary<PointerUpdateKind, Func<ICommand>> mouseButtons;

    /// <summary>
    /// The top level the handler listens on, while the control is in one.
    /// </summary>
    private TopLevel? topLevel;

    /// <summary>
    /// Whether the last key pressed was a shortcut, whose text input is still to be swallowed.
    /// </summary>
    private bool shortcutTextPending;

    /// <summary>
    /// Listens on the top level of <paramref name="control"/> for as long as the control is in one, and runs the
    /// commands of <paramref name="shell"/>.
    /// </summary>
    public ShellInputHandler(Control control, IShellViewModel shell) {
        this.shell = shell;
        shortcuts = [
            new(new(Key.T, KeyModifiers.Control), () => shell.NewTabCommand),
            new(new(Key.W, KeyModifiers.Control), () => shell.CloseSelectedTabCommand),
            new(new(Key.Tab, KeyModifiers.Control), () => shell.SelectNextTabCommand),
            new(new(Key.Tab, KeyModifiers.Control | KeyModifiers.Shift), () => shell.SelectPreviousTabCommand),
            new(new(Key.T, KeyModifiers.Control | KeyModifiers.Shift), () => shell.RestoreLastClosedTabCommand),
            new(new(Key.BrowserBack), BackCommand),
            new(new(Key.Left, KeyModifiers.Alt), BackCommand),
            new(new(Key.BrowserForward), ForwardCommand),
            new(new(Key.Right, KeyModifiers.Alt), ForwardCommand),
            .. Enumerable.Range(FirstTabNumber, TabNumberCount).Select(number => new Shortcut(
                new(Key.D0 + number, KeyModifiers.Control), () => shell.SelectTabByNumberCommand, number))
        ];
        mouseButtons = new Dictionary<PointerUpdateKind, Func<ICommand>> {
            [PointerUpdateKind.XButton1Pressed] = BackCommand,
            [PointerUpdateKind.XButton2Pressed] = ForwardCommand
        };
        control.AttachedToVisualTree += (_, _) => ListenOn(TopLevel.GetTopLevel(control));
        control.DetachedFromVisualTree += (_, _) => ListenOn(null);
        ListenOn(TopLevel.GetTopLevel(control));
    }

    /// <summary>
    /// Stops listening on the top level of before and listens on <paramref name="newTopLevel"/>, if any.
    /// </summary>
    private void ListenOn(TopLevel? newTopLevel) {
        topLevel?.RemoveHandler(InputElement.KeyDownEvent, OnKeyDown);
        topLevel?.RemoveHandler(InputElement.TextInputEvent, OnTextInput);
        topLevel?.RemoveHandler(InputElement.PointerPressedEvent, OnPointerPressed);
        topLevel = newTopLevel;
        topLevel?.AddHandler(InputElement.KeyDownEvent, OnKeyDown, RoutingStrategies.Tunnel);
        topLevel?.AddHandler(InputElement.TextInputEvent, OnTextInput, RoutingStrategies.Tunnel);
        topLevel?.AddHandler(InputElement.PointerPressedEvent, OnPointerPressed, RoutingStrategies.Tunnel);
    }

    /// <summary>
    /// Runs the command of the shortcut that <paramref name="press"/> matches, if any, and marks the press as handled
    /// when the command ran.
    /// </summary>
    private void OnKeyDown(object? sender, KeyEventArgs press) {
        Shortcut? shortcut = shortcuts.FirstOrDefault(candidate => candidate.Gesture.Matches(press));
        shortcutTextPending = shortcut is not null && TryRun(shortcut.Command(), shortcut.Parameter);
        press.Handled |= shortcutTextPending;
    }

    /// <summary>
    /// Marks <paramref name="input"/> as handled when it follows a shortcut.
    /// </summary>
    private void OnTextInput(object? sender, TextInputEventArgs input) {
        input.Handled |= shortcutTextPending;
        shortcutTextPending = false;
    }

    /// <summary>
    /// Runs the command of the mouse button that <paramref name="press"/> pressed, if the handler takes it, and marks
    /// the press as handled when the command ran.
    /// </summary>
    private void OnPointerPressed(object? sender, PointerPressedEventArgs press) {
        if (mouseButtons.TryGetValue(press.GetCurrentPoint(null).Properties.PointerUpdateKind,
            out Func<ICommand>? command)) {
            press.Handled |= TryRun(command(), null);
        }
    }

    /// <summary>
    /// The command that goes back in the history of the selected tab's page.
    /// </summary>
    private ICommand BackCommand() => shell.SelectedTab.Page.History.GoBackCommand;

    /// <summary>
    /// The command that goes forward in the history of the selected tab's page.
    /// </summary>
    private ICommand ForwardCommand() => shell.SelectedTab.Page.History.GoForwardCommand;

    /// <summary>
    /// Runs <paramref name="command"/> with <paramref name="parameter"/> when it can run, and returns whether it ran.
    /// </summary>
    private static bool TryRun(ICommand command, object? parameter) {
        if (!command.CanExecute(parameter)) {
            return false;
        }

        command.Execute(parameter);
        return true;
    }

    /// <summary>
    /// A key with its modifiers, the command it runs and the parameter it hands the command.
    /// </summary>
    /// <param name="Gesture">The key and its modifiers.</param>
    /// <param name="Command">Gives the command to run, looked up when the key is pressed.</param>
    /// <param name="Parameter">The parameter of the command.</param>
    private sealed record Shortcut(KeyGesture Gesture, Func<ICommand> Command, object? Parameter = null);
}