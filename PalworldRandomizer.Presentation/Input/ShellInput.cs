using System.Windows.Input;
using PalworldRandomizer.Presentation.Elements;
using PalworldRandomizer.Presentation.ViewModels;

namespace PalworldRandomizer.Presentation.Input;

/// <summary>
/// The table of the shell's keys and mouse buttons. Each key with its modifiers and each button in the table runs a
/// command of <paramref name="shell"/> or of the history of its selected tab's page, when that command can run. A key
/// or button that is not in the table, or whose command cannot run, runs nothing. While a list of
/// <paramref name="popUpLists"/> is open, the list's keys act on it first: Escape closes it, and Down, Tab, Up and
/// Shift+Tab move its keyboard focus from row to row. A list key counts as taken only while a list is open.
/// </summary>
public sealed class ShellInput(IShellViewModel shell, IReadOnlyList<PopUpListElement> popUpLists) : IShellInput {
    /// <summary>
    /// The number of the first tab that a digit key with Ctrl selects.
    /// </summary>
    private const int FirstTabNumber = 1;

    /// <summary>
    /// The digit keys that select a tab by number with Ctrl, in the order of their numbers.
    /// </summary>
    private static readonly IReadOnlyList<ShellKey> DigitKeys = [
        ShellKey.Digit1, ShellKey.Digit2, ShellKey.Digit3, ShellKey.Digit4, ShellKey.Digit5, ShellKey.Digit6,
        ShellKey.Digit7, ShellKey.Digit8, ShellKey.Digit9
    ];

    /// <summary>
    /// The keys the table takes, each with its modifiers and the command it runs.
    /// </summary>
    private static readonly IReadOnlyList<Shortcut> Shortcuts = [
        new(ShellKey.LetterT, ShellKeyModifiers.Control, viewModel => viewModel.NewTabCommand),
        new(ShellKey.LetterW, ShellKeyModifiers.Control, viewModel => viewModel.CloseSelectedTabCommand),
        new(ShellKey.Tab, ShellKeyModifiers.Control, viewModel => viewModel.SelectNextTabCommand),
        new(ShellKey.Tab, ShellKeyModifiers.Control | ShellKeyModifiers.Shift,
            viewModel => viewModel.SelectPreviousTabCommand),
        new(ShellKey.LetterT, ShellKeyModifiers.Control | ShellKeyModifiers.Shift,
            viewModel => viewModel.RestoreLastClosedTabCommand),
        new(ShellKey.BrowserBack, ShellKeyModifiers.None, BackCommand),
        new(ShellKey.Left, ShellKeyModifiers.Alt, BackCommand),
        new(ShellKey.BrowserForward, ShellKeyModifiers.None, ForwardCommand),
        new(ShellKey.Right, ShellKeyModifiers.Alt, ForwardCommand),
        .. DigitKeys.Select((key, index) => new Shortcut(key, ShellKeyModifiers.Control,
            viewModel => viewModel.SelectTabByNumberCommand, index + FirstTabNumber))
    ];

    /// <summary>
    /// The mouse buttons the table takes, each with the command it runs.
    /// </summary>
    private static readonly IReadOnlyDictionary<PointerButton, Func<IShellViewModel, ICommand>> Buttons =
        new Dictionary<PointerButton, Func<IShellViewModel, ICommand>> {
            [PointerButton.Back] = BackCommand,
            [PointerButton.Forward] = ForwardCommand
        };

    /// <summary>
    /// The keys that act on an open pop-up list, each with its modifiers and what it does to the list.
    /// </summary>
    private static readonly IReadOnlyList<ListKey> ListKeys = [
        new(ShellKey.Escape, ShellKeyModifiers.None, static list => list.Close()),
        new(ShellKey.Down, ShellKeyModifiers.None, static list => list.FocusNextRow()),
        new(ShellKey.Tab, ShellKeyModifiers.None, static list => list.FocusNextRow()),
        new(ShellKey.Up, ShellKeyModifiers.None, static list => list.FocusPreviousRow()),
        new(ShellKey.Tab, ShellKeyModifiers.Shift, static list => list.FocusPreviousRow())
    ];

    /// <inheritdoc/>
    public bool HandleKey(ShellKey key, ShellKeyModifiers modifiers) =>
        ActOnOpenList(key, modifiers) || RunShortcut(key, modifiers);

    /// <inheritdoc/>
    public bool HandleButton(PointerButton button) =>
        Buttons.TryGetValue(button, out Func<IShellViewModel, ICommand>? command) && TryRun(command(shell), null);

    /// <summary>
    /// Runs the command of the shortcut of <paramref name="key"/> with <paramref name="modifiers"/>, and returns
    /// whether it ran.
    /// </summary>
    private bool RunShortcut(ShellKey key, ShellKeyModifiers modifiers) {
        Shortcut? shortcut = Shortcuts.FirstOrDefault(
            candidate => candidate.Key == key && candidate.Modifiers == modifiers);
        return shortcut is not null && TryRun(shortcut.Command(shell), shortcut.Parameter);
    }

    /// <summary>
    /// Does to the open pop-up list what the list key of <paramref name="key"/> with <paramref name="modifiers"/> does,
    /// and returns whether a list was open and the key is a list key.
    /// </summary>
    private bool ActOnOpenList(ShellKey key, ShellKeyModifiers modifiers) {
        PopUpListElement? openList = popUpLists.FirstOrDefault(static list => list.IsShown);
        ListKey? listKey = ListKeys.FirstOrDefault(
            candidate => candidate.Key == key && candidate.Modifiers == modifiers);

        if (openList is null || listKey is null) {
            return false;
        }

        listKey.Act(openList);
        return true;
    }

    /// <summary>
    /// The command of <paramref name="viewModel"/> that goes back in the history of the selected tab's page.
    /// </summary>
    private static ICommand BackCommand(IShellViewModel viewModel) => viewModel.SelectedTab.Page.History.GoBackCommand;

    /// <summary>
    /// The command of <paramref name="viewModel"/> that goes forward in the history of the selected tab's page.
    /// </summary>
    private static ICommand ForwardCommand(IShellViewModel viewModel) =>
        viewModel.SelectedTab.Page.History.GoForwardCommand;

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
    /// <param name="Key">The key.</param>
    /// <param name="Modifiers">The modifier keys held with it.</param>
    /// <param name="Command">Gives the command to run from the shell, looked up when the key is pressed.</param>
    /// <param name="Parameter">The parameter of the command.</param>
    private sealed record Shortcut(
        ShellKey Key, ShellKeyModifiers Modifiers, Func<IShellViewModel, ICommand> Command, object? Parameter = null);

    /// <summary>
    /// A key with its modifiers and what it does to an open pop-up list.
    /// </summary>
    /// <param name="Key">The key.</param>
    /// <param name="Modifiers">The modifier keys held with it.</param>
    /// <param name="Act">What the key does to the open list.</param>
    private sealed record ListKey(ShellKey Key, ShellKeyModifiers Modifiers, Action<PopUpListElement> Act);
}