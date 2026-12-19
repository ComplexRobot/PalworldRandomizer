using System.Collections.ObjectModel;
using System.ComponentModel;
using System.Windows.Input;
using PalworldRandomizer.Presentation.Strip;

namespace PalworldRandomizer.Presentation.ViewModels;

/// <summary>
/// The app shell: the entries of the tab strip in their order, the selected tab, what the user can do with them, and
/// what the title row shows besides the tab's title.
/// </summary>
public interface IShellViewModel : INotifyPropertyChanged {
    /// <summary>
    /// The entries of the strip in their order, each an <see cref="ITabViewModel"/> or an
    /// <see cref="IClosedTabViewModel"/>.
    /// </summary>
    ReadOnlyObservableCollection<object> Entries { get; }

    /// <summary>
    /// The selected tab.
    /// </summary>
    ITabViewModel SelectedTab { get; set; }

    /// <summary>
    /// Adds a tab with a New Tab page after the last entry and selects it.
    /// </summary>
    ICommand NewTabCommand { get; }

    /// <summary>
    /// Closes the tab given and leaves its Undo item in its place, and does nothing when the tab is no longer among
    /// the entries.
    /// </summary>
    ICommand CloseTabCommand { get; }

    /// <summary>
    /// Closes the selected tab and leaves its Undo item in its place.
    /// </summary>
    ICommand CloseSelectedTabCommand { get; }

    /// <summary>
    /// Puts the tab of the Undo item given back in the item's place and selects it, and does nothing when the item
    /// is no longer among the entries.
    /// </summary>
    ICommand RestoreTabCommand { get; }

    /// <summary>
    /// Brings back the tab closed last whose Undo item is still there, and does nothing when none is.
    /// </summary>
    ICommand RestoreLastClosedTabCommand { get; }

    /// <summary>
    /// Selects the first tab that shows the Settings page, or adds one after the last entry and selects it.
    /// </summary>
    ICommand OpenSettingsCommand { get; }

    /// <summary>
    /// Selects the tab after the selected one, or the first tab after the last one.
    /// </summary>
    ICommand SelectNextTabCommand { get; }

    /// <summary>
    /// Selects the tab before the selected one, or the last tab before the first one.
    /// </summary>
    ICommand SelectPreviousTabCommand { get; }

    /// <summary>
    /// Selects the tab of the number given, counting the tabs from 1 and skipping Undo items, and does nothing when
    /// the strip holds fewer tabs than that number.
    /// </summary>
    ICommand SelectTabByNumberCommand { get; }

    /// <summary>
    /// The version of the build up to its first plus sign, or all of it when it has none.
    /// </summary>
    string VersionText { get; }

    /// <summary>
    /// The word for the kind of build in the current language.
    /// </summary>
    string BuildKindText { get; }

    /// <summary>
    /// The language selector that the shell was handed.
    /// </summary>
    ILanguageSelectorViewModel LanguageSelector { get; }

    /// <summary>
    /// The tab strip that shows the entries, which a UI draws and reports the pointer's acts to.
    /// </summary>
    ITabStrip TabStrip { get; }

    /// <summary>
    /// Moves <paramref name="tab"/> among the entries so that it becomes the entry at <paramref name="index"/>, and
    /// does nothing when the tab is no longer among the entries.
    /// </summary>
    void MoveTab(ITabViewModel tab, int index);
}