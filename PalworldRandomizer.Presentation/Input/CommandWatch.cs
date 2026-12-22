using System.ComponentModel;
using System.Windows.Input;
using PalworldRandomizer.Presentation.ViewModels;

namespace PalworldRandomizer.Presentation.Input;

/// <summary>
/// Watches whether commands of a shell can run. It follows the shell and its selected tab, because another tab or
/// another page brings the commands of another history, and holds on to no command that the shell left.
/// </summary>
internal sealed class CommandWatch {
    /// <summary>
    /// The shell whose commands are watched.
    /// </summary>
    private readonly IShellViewModel _shell;

    /// <summary>
    /// Gives the commands to watch while the shell is as it is now.
    /// </summary>
    private readonly Func<IEnumerable<ICommand>> _commands;

    /// <summary>
    /// The selected tab, whose changes the watch follows.
    /// </summary>
    private ITabViewModel _selectedTab;

    /// <summary>
    /// The commands watched now, each once.
    /// </summary>
    private List<ICommand> _watched = [];

    /// <summary>
    /// Watches the commands that <paramref name="commands"/> gives, which it asks again after each change of
    /// <paramref name="shell"/> or of its selected tab.
    /// </summary>
    public CommandWatch(IShellViewModel shell, Func<IEnumerable<ICommand>> commands) {
        _shell = shell;
        _commands = commands;
        _selectedTab = shell.SelectedTab;
        shell.PropertyChanged += OnShellOrTabChanged;
        Watch();
    }

    /// <summary>
    /// Raised when a watched command may have started or stopped being able to run, and when the watch asked for the
    /// commands again.
    /// </summary>
    public event EventHandler? Changed;

    /// <summary>
    /// Watches the commands that the shell has now in place of those watched so far.
    /// </summary>
    private void OnShellOrTabChanged(object? sender, PropertyChangedEventArgs change) {
        _selectedTab.PropertyChanged -= OnShellOrTabChanged;
        _watched.ForEach(command => command.CanExecuteChanged -= OnCommandChanged);
        _selectedTab = _shell.SelectedTab;
        Watch();
        Changed?.Invoke(this, EventArgs.Empty);
    }

    /// <summary>
    /// Reports that a watched command may have started or stopped being able to run.
    /// </summary>
    private void OnCommandChanged(object? sender, EventArgs change) => Changed?.Invoke(this, EventArgs.Empty);

    /// <summary>
    /// Starts to follow the selected tab and the commands that the shell has now.
    /// </summary>
    private void Watch() {
        _selectedTab.PropertyChanged += OnShellOrTabChanged;
        _watched = [.. _commands().Distinct()];
        _watched.ForEach(command => command.CanExecuteChanged += OnCommandChanged);
    }
}