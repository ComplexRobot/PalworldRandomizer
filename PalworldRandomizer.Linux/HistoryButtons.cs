using System.ComponentModel;
using System.Windows.Input;
using PalworldRandomizer.Presentation.Symbols;
using PalworldRandomizer.Presentation.ViewModels;

namespace PalworldRandomizer.Linux;

/// <summary>
/// The back and forward buttons of the history of the selected tab's page. They show only while that history holds
/// more than one entry, and each is enabled while its command can run. A right-click on either opens a
/// <see cref="HistoryMenu"/> of the entries that lie its way, nearest first.
/// </summary>
internal sealed class HistoryButtons {
    /// <summary>
    /// The space between the two buttons, in pixels.
    /// </summary>
    private const int ButtonSpacing = 4;

    /// <summary>
    /// The style class of <see cref="buttons"/>, which the history section of the style sheet styles.
    /// </summary>
    private const string StyleClass = "history-buttons";

    /// <summary>
    /// The shell whose selected tab the buttons follow.
    /// </summary>
    private readonly IShellViewModel shell;

    /// <summary>
    /// The row that holds the two buttons.
    /// </summary>
    private readonly Gtk.Box buttons = Gtk.Box.New(Gtk.Orientation.Horizontal, ButtonSpacing);

    /// <summary>
    /// The back button.
    /// </summary>
    private readonly Gtk.Button backButton;

    /// <summary>
    /// The forward button.
    /// </summary>
    private readonly Gtk.Button forwardButton;

    /// <summary>
    /// The selected tab, whose change of page the buttons follow.
    /// </summary>
    private ITabViewModel tab;

    /// <summary>
    /// The history the buttons move in, the one of the page of <see cref="tab"/>.
    /// </summary>
    private INavigationHistory history;

    /// <summary>
    /// Builds the buttons with the arrow characters of <paramref name="symbols"/> for the history of the page of
    /// <paramref name="shell"/>'s selected tab, and follows the selected tab and its page from then on.
    /// </summary>
    public HistoryButtons(IShellViewModel shell, ISymbolCharacters symbols) {
        this.shell = shell;
        tab = shell.SelectedTab;
        history = tab.Page.History;
        backButton = HistoryButton(symbols.ArrowLeft, static shown => shown.GoBackCommand,
            static shown => shown.EntriesBehind);
        forwardButton = HistoryButton(symbols.ArrowRight, static shown => shown.GoForwardCommand,
            static shown => shown.EntriesAhead);
        buttons.AddCssClass(StyleClass);
        buttons.Append(backButton);
        buttons.Append(forwardButton);
        shell.PropertyChanged += FollowSelectedTab;
        tab.PropertyChanged += FollowSelectedTab;
        Listen(history);
        ShowHistory();
    }

    /// <summary>
    /// The row of the two buttons, for the place of the history buttons in the page area.
    /// </summary>
    public Gtk.Widget Widget => buttons;

    /// <summary>
    /// A button that shows <paramref name="symbol"/>, on a click runs the command that <paramref name="command"/>
    /// picks from the shown history, and on a right-click opens a <see cref="HistoryMenu"/> under itself of the
    /// entries that <paramref name="entries"/> picks from it.
    /// </summary>
    private Gtk.Button HistoryButton(string symbol, Func<INavigationHistory, ICommand> command,
        Func<INavigationHistory, IReadOnlyList<HistoryEntry>> entries) {
        var button = Gtk.Button.New();
        button.SetChild(Gtk.Label.New(symbol));
        button.OnClicked += (_, _) => command(history).Execute(null);
        HistoryMenu menu = new(button);
        var rightClick = Gtk.GestureClick.New();
        rightClick.SetButton(Gdk.Constants.BUTTON_SECONDARY);
        rightClick.OnPressed += (_, _) => menu.Open(entries(history), history.GoToCommand);
        button.AddController(rightClick);
        return button;
    }

    /// <summary>
    /// Moves the buttons to the history of the page of the shell's selected tab, which a new selected tab or a new
    /// page in the tab may have changed, and shows it.
    /// </summary>
    private void FollowSelectedTab(object? sender, PropertyChangedEventArgs change) {
        tab.PropertyChanged -= FollowSelectedTab;
        Ignore(history);
        tab = shell.SelectedTab;
        history = tab.Page.History;
        tab.PropertyChanged += FollowSelectedTab;
        Listen(history);
        ShowHistory();
    }

    /// <summary>
    /// Shows the state of the history again when <paramref name="shown"/> or one of its back and forward commands
    /// reports a change.
    /// </summary>
    private void Listen(INavigationHistory shown) {
        shown.PropertyChanged += OnHistoryChanged;
        shown.GoBackCommand.CanExecuteChanged += OnHistoryChanged;
        shown.GoForwardCommand.CanExecuteChanged += OnHistoryChanged;
    }

    /// <summary>
    /// Stops what <see cref="Listen"/> started for <paramref name="shown"/>.
    /// </summary>
    private void Ignore(INavigationHistory shown) {
        shown.PropertyChanged -= OnHistoryChanged;
        shown.GoBackCommand.CanExecuteChanged -= OnHistoryChanged;
        shown.GoForwardCommand.CanExecuteChanged -= OnHistoryChanged;
    }

    /// <summary>
    /// Shows the state of the history after a change that it or one of its commands reported.
    /// </summary>
    private void OnHistoryChanged(object? sender, EventArgs change) => ShowHistory();

    /// <summary>
    /// Shows the buttons while the history holds more than one entry, and enables each while its command can run.
    /// </summary>
    private void ShowHistory() {
        backButton.SetVisible(history.HasMoreThanOneEntry);
        forwardButton.SetVisible(history.HasMoreThanOneEntry);
        backButton.SetSensitive(history.GoBackCommand.CanExecute(null));
        forwardButton.SetSensitive(history.GoForwardCommand.CanExecute(null));
    }
}