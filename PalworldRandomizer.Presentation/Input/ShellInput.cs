using System.Windows.Input;
using PalworldRandomizer.Presentation.Elements;
using PalworldRandomizer.Presentation.ViewModels;

namespace PalworldRandomizer.Presentation.Input;

/// <summary>
/// The table of the shell's keys and mouse buttons on one system. Each key with its modifiers and each button in the
/// table runs a command of the shell or of the history of its selected tab's page, when that command can run. A key or
/// button that is not in the table, or whose command cannot run, runs nothing. New tab, close tab, restore and the
/// digits take Command on macOS and Control elsewhere, and the other of the two keys does nothing for them. Control+Tab
/// and Control+Shift+Tab select the next and the previous tab everywhere, and on macOS Shift+Command+] and
/// Shift+Command+[ do too. Back and forward are Command+[ and Command+] on macOS, where Option+Left and Option+Right
/// stay with the focused control, and Alt+Left and Alt+Right elsewhere. The Back and Forward keys and the side buttons
/// of the mouse go back and forward everywhere. While a pop-up list is open, the list's keys act on it first: Escape
/// closes it, and Down, Tab, Up and Shift+Tab move its keyboard focus from row to row. A list key counts as taken only
/// while a list is open. The text that follows a key is dropped when the key was taken, and when Control or Command was
/// held with it and Alt was not.
/// </summary>
public sealed class ShellInput : IShellInput {
    /// <summary>
    /// The number of the first tab that a digit key selects.
    /// </summary>
    private const int _firstTabNumber = 1;

    /// <summary>
    /// The modifier keys of which one, held without Alt, drops the text that follows a key.
    /// </summary>
    private const ShellKeyModifiers _textDroppingModifiers = ShellKeyModifiers.Control | ShellKeyModifiers.Command;

    /// <summary>
    /// The modifier key that keeps the text that follows a key, whatever else is held.
    /// </summary>
    private const ShellKeyModifiers _textKeepingModifiers = ShellKeyModifiers.Alt;

    /// <summary>
    /// The digit keys that select a tab by number, in the order of their numbers.
    /// </summary>
    private static readonly IReadOnlyList<ShellKey> _digitKeys = [
        ShellKey.Digit1, ShellKey.Digit2, ShellKey.Digit3, ShellKey.Digit4, ShellKey.Digit5, ShellKey.Digit6,
        ShellKey.Digit7, ShellKey.Digit8, ShellKey.Digit9
    ];

    /// <summary>
    /// The keys that every system takes, each with its modifiers and the command it runs.
    /// </summary>
    private static readonly IReadOnlyList<Shortcut> _sharedShortcuts = [
        new(ShellKey.Tab, ShellKeyModifiers.Control, static viewModel => viewModel.SelectNextTabCommand),
        new(ShellKey.Tab, ShellKeyModifiers.Control | ShellKeyModifiers.Shift,
            static viewModel => viewModel.SelectPreviousTabCommand),
        new(ShellKey.BrowserBack, ShellKeyModifiers.None, BackCommand),
        new(ShellKey.BrowserForward, ShellKeyModifiers.None, ForwardCommand)
    ];

    /// <summary>
    /// The keys of each system: the modifier of its tab keys and digits, and the keys that only it takes.
    /// </summary>
    private static readonly IReadOnlyDictionary<ShortcutSystem, SystemKeys> _systems =
        new Dictionary<ShortcutSystem, SystemKeys> {
            [ShortcutSystem.MacOS] = new(ShellKeyModifiers.Command, [
                new(ShellKey.CloseBracket, ShellKeyModifiers.Command | ShellKeyModifiers.Shift,
                    static viewModel => viewModel.SelectNextTabCommand),
                new(ShellKey.OpenBracket, ShellKeyModifiers.Command | ShellKeyModifiers.Shift,
                    static viewModel => viewModel.SelectPreviousTabCommand),
                new(ShellKey.OpenBracket, ShellKeyModifiers.Command, BackCommand),
                new(ShellKey.CloseBracket, ShellKeyModifiers.Command, ForwardCommand)
            ]),
            [ShortcutSystem.WindowsAndLinux] = new(ShellKeyModifiers.Control, [
                new(ShellKey.Left, ShellKeyModifiers.Alt, BackCommand),
                new(ShellKey.Right, ShellKeyModifiers.Alt, ForwardCommand)
            ])
        };

    /// <summary>
    /// The mouse buttons the table takes, each with the command it runs.
    /// </summary>
    private static readonly IReadOnlyDictionary<PointerButton, Func<IShellViewModel, ICommand>> _buttons =
        new Dictionary<PointerButton, Func<IShellViewModel, ICommand>> {
            [PointerButton.Back] = BackCommand,
            [PointerButton.Forward] = ForwardCommand
        };

    /// <summary>
    /// The keys that act on an open pop-up list, each with its modifiers and what it does to the list.
    /// </summary>
    private static readonly IReadOnlyList<ListKey> _listKeys = [
        new(ShellKey.Escape, ShellKeyModifiers.None, static list => list.Close()),
        new(ShellKey.Down, ShellKeyModifiers.None, static list => list.FocusNextRow()),
        new(ShellKey.Tab, ShellKeyModifiers.None, static list => list.FocusNextRow()),
        new(ShellKey.Up, ShellKeyModifiers.None, static list => list.FocusPreviousRow()),
        new(ShellKey.Tab, ShellKeyModifiers.Shift, static list => list.FocusPreviousRow())
    ];

    /// <summary>
    /// The shell whose commands the table runs.
    /// </summary>
    private readonly IShellViewModel _shell;

    /// <summary>
    /// The pop-up lists that the list keys act on while one of them is open.
    /// </summary>
    private readonly IReadOnlyList<PopUpListElement> _popUpLists;

    /// <summary>
    /// The keys the table takes on the system, each with its modifiers and the command it runs.
    /// </summary>
    private readonly IReadOnlyList<Shortcut> _shortcuts;

    /// <summary>
    /// Whether the text that follows the last key is to be dropped.
    /// </summary>
    private bool _dropsNextText;

    /// <summary>
    /// The table of <paramref name="system"/> on the commands of <paramref name="shell"/>, with the list keys acting on
    /// the open one of <paramref name="popUpLists"/>. The policy follows the commands and the lists.
    /// </summary>
    public ShellInput(IShellViewModel shell, IReadOnlyList<PopUpListElement> popUpLists, ShortcutSystem system) {
        _shell = shell;
        _popUpLists = popUpLists;
        SystemKeys systemKeys = _systems[system];
        _shortcuts = [.. TabShortcuts(systemKeys.TabModifier), .. _sharedShortcuts, .. systemKeys.Shortcuts];
        Policy = CurrentPolicy();
        CommandWatch watch = new(shell, Commands);
        watch.Changed += (_, _) => RenewPolicy();
        popUpLists.ToList().ForEach(list => list.Changed += (_, _) => RenewPolicy());
    }

    /// <inheritdoc/>
    public event EventHandler? PolicyChanged;

    /// <inheritdoc/>
    public InputPolicy Policy { get; private set; }

    /// <summary>
    /// The first pop-up list that is open, or null while none is.
    /// </summary>
    private PopUpListElement? OpenList => _popUpLists.FirstOrDefault(static list => list.IsShown);

    /// <inheritdoc/>
    public bool HandleKey(ShellKey key, ShellKeyModifiers modifiers) {
        bool taken = ActOnOpenList(key, modifiers) || RunShortcut(key, modifiers);
        _dropsNextText = taken || DropsTextAfter(modifiers);
        return taken;
    }

    /// <inheritdoc/>
    public bool HandleTextInput() {
        bool dropped = _dropsNextText;
        _dropsNextText = false;
        return dropped;
    }

    /// <inheritdoc/>
    public bool HandleButton(PointerButton button) =>
        _buttons.TryGetValue(button, out Func<IShellViewModel, ICommand>? command) && TryRun(command(_shell), null);

    /// <summary>
    /// The keys of new tab, close tab, restore and the digits, each with <paramref name="tabModifier"/> held.
    /// </summary>
    private static IEnumerable<Shortcut> TabShortcuts(ShellKeyModifiers tabModifier) => [
        new(ShellKey.LetterT, tabModifier, static viewModel => viewModel.NewTabCommand),
        new(ShellKey.LetterW, tabModifier, static viewModel => viewModel.CloseSelectedTabCommand),
        new(ShellKey.LetterT, tabModifier | ShellKeyModifiers.Shift,
            static viewModel => viewModel.RestoreLastClosedTabCommand),
        .. _digitKeys.Select((key, index) => new Shortcut(key, tabModifier,
            static viewModel => viewModel.SelectTabByNumberCommand, index + _firstTabNumber))
    ];

    /// <summary>
    /// Whether the text that follows a key held with <paramref name="modifiers"/> is dropped, whatever the key did:
    /// when Control or Command is held, and Alt is not.
    /// </summary>
    private static bool DropsTextAfter(ShellKeyModifiers modifiers) =>
        (modifiers & _textDroppingModifiers) != ShellKeyModifiers.None
        && (modifiers & _textKeepingModifiers) == ShellKeyModifiers.None;

    /// <summary>
    /// The commands that the table runs while the shell is as it is now.
    /// </summary>
    private IEnumerable<ICommand> Commands() =>
        _shortcuts.Select(static shortcut => shortcut.Command).Concat(_buttons.Values)
            .Select(command => command(_shell));

    /// <summary>
    /// Makes what the shell input would act on right now the policy, and reports it when it differs from the policy so
    /// far.
    /// </summary>
    private void RenewPolicy() {
        InputPolicy policy = CurrentPolicy();

        if (policy == Policy) {
            return;
        }

        Policy = policy;
        PolicyChanged?.Invoke(this, EventArgs.Empty);
    }

    /// <summary>
    /// What the shell input would act on right now: the list keys while a pop-up list is open, and each key and button
    /// of the table whose command can run.
    /// </summary>
    private InputPolicy CurrentPolicy() {
        IEnumerable<KeyPress> listKeys = OpenList is null
            ? []
            : _listKeys.Select(static listKey => new KeyPress(listKey.Key, listKey.Modifiers));
        IEnumerable<KeyPress> shortcuts = _shortcuts
            .Where(shortcut => shortcut.Command(_shell).CanExecute(shortcut.Parameter))
            .Select(static shortcut => new KeyPress(shortcut.Key, shortcut.Modifiers));
        IEnumerable<PointerButton> buttons = _buttons
            .Where(button => button.Value(_shell).CanExecute(null))
            .Select(static button => button.Key);
        return new([.. listKeys, .. shortcuts], [.. buttons], _textDroppingModifiers, _textKeepingModifiers);
    }

    /// <summary>
    /// Runs the command of the shortcut of <paramref name="key"/> with <paramref name="modifiers"/>, and returns
    /// whether it ran.
    /// </summary>
    private bool RunShortcut(ShellKey key, ShellKeyModifiers modifiers) {
        Shortcut? shortcut = _shortcuts.FirstOrDefault(
            candidate => candidate.Key == key && candidate.Modifiers == modifiers);
        return shortcut is not null && TryRun(shortcut.Command(_shell), shortcut.Parameter);
    }

    /// <summary>
    /// Does to the open pop-up list what the list key of <paramref name="key"/> with <paramref name="modifiers"/> does,
    /// and returns whether a list was open and the key is a list key.
    /// </summary>
    private bool ActOnOpenList(ShellKey key, ShellKeyModifiers modifiers) {
        PopUpListElement? openList = OpenList;
        ListKey? listKey = _listKeys.FirstOrDefault(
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
    /// The keys of one system.
    /// </summary>
    /// <param name="TabModifier">The modifier key of new tab, close tab, restore and the digits.</param>
    /// <param name="Shortcuts">The keys that only this system takes, each with its modifiers and command.</param>
    private sealed record SystemKeys(ShellKeyModifiers TabModifier, IReadOnlyList<Shortcut> Shortcuts);

    /// <summary>
    /// A key with its modifiers and what it does to an open pop-up list.
    /// </summary>
    /// <param name="Key">The key.</param>
    /// <param name="Modifiers">The modifier keys held with it.</param>
    /// <param name="Act">What the key does to the open list.</param>
    private sealed record ListKey(ShellKey Key, ShellKeyModifiers Modifiers, Action<PopUpListElement> Act);
}