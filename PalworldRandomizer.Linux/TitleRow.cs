using System.ComponentModel;
using PalworldRandomizer.Presentation.Symbols;
using PalworldRandomizer.Presentation.ViewModels;

namespace PalworldRandomizer.Linux;

/// <summary>
/// The title row under the tab strip: the symbol Grid and the title of the selected tab's page at the left, and the
/// build's version as a badge followed by the word for the kind of build at the right.
/// </summary>
internal static class TitleRow {
    /// <summary>
    /// The style class of the title row.
    /// </summary>
    private const string RowClass = "title-row";

    /// <summary>
    /// The style class of a text drawn in the Fluent symbol font.
    /// </summary>
    private const string SymbolClass = "symbol";

    /// <summary>
    /// The style class of the selected tab's title.
    /// </summary>
    private const string TitleClass = "tab-title";

    /// <summary>
    /// The style class of the version badge.
    /// </summary>
    private const string VersionBadgeClass = "version-badge";

    /// <summary>
    /// The style class of the word for the kind of build.
    /// </summary>
    private const string BuildKindClass = "build-kind";

    /// <summary>
    /// Builds the title row of <paramref name="shell"/>, with the symbol Grid of <paramref name="symbols"/>, and keeps
    /// its title and its word for the kind of build up to date.
    /// </summary>
    public static Gtk.Widget Build(IShellViewModel shell, ISymbolCharacters symbols) {
        var title = Text(shell.SelectedTab.Title, TitleClass);
        title.SetHexpand(true);
        title.SetXalign(0);
        title.SetEllipsize(Pango.EllipsizeMode.End);
        FollowSelectedTab(shell, title);
        var buildKind = Text(shell.BuildKindText, BuildKindClass);
        shell.PropertyChanged += (_, changed) => {
            if (changed.PropertyName == nameof(IShellViewModel.BuildKindText)) {
                buildKind.SetText(shell.BuildKindText);
            }
        };
        var row = Gtk.Box.New(Gtk.Orientation.Horizontal, 0);
        row.AddCssClass(RowClass);
        row.Append(Text(symbols.Grid, SymbolClass));
        row.Append(title);
        row.Append(Text(shell.VersionText, VersionBadgeClass));
        row.Append(buildKind);
        return row;
    }

    /// <summary>
    /// A label that shows <paramref name="text"/> and has the style class <paramref name="styleClass"/>.
    /// </summary>
    private static Gtk.Label Text(string text, string styleClass) {
        var label = Gtk.Label.New(text);
        label.AddCssClass(styleClass);
        return label;
    }

    /// <summary>
    /// Shows in <paramref name="title"/> the title of the selected tab of <paramref name="shell"/> whenever another tab
    /// is selected or the selected tab's title changes.
    /// </summary>
    private static void FollowSelectedTab(IShellViewModel shell, Gtk.Label title) {
        var selectedTab = shell.SelectedTab;
        selectedTab.PropertyChanged += OnTabChanged;
        shell.PropertyChanged += (_, changed) => {
            if (changed.PropertyName == nameof(IShellViewModel.SelectedTab)) {
                selectedTab.PropertyChanged -= OnTabChanged;
                selectedTab = shell.SelectedTab;
                selectedTab.PropertyChanged += OnTabChanged;
                title.SetText(selectedTab.Title);
            }
        };

        void OnTabChanged(object? sender, PropertyChangedEventArgs changed) {
            if (sender is ITabViewModel tab && changed.PropertyName == nameof(ITabViewModel.Title)) {
                title.SetText(tab.Title);
            }
        }
    }
}