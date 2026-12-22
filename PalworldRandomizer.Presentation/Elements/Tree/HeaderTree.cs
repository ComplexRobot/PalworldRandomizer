using System.ComponentModel;
using PalworldRandomizer.Presentation.Localization;
using PalworldRandomizer.Presentation.Strip;
using PalworldRandomizer.Presentation.Symbols;
using PalworldRandomizer.Presentation.ViewModels;

namespace PalworldRandomizer.Presentation.Elements.Tree;

/// <summary>
/// The header of the window's tree: the tab strip with the app icon before the first tab and, at the right end of its
/// first row, the language button with its list of languages and the settings button. The elements follow the shell,
/// its language selector and the texts.
/// </summary>
public sealed class HeaderTree {
    /// <summary>
    /// The key of the text of an Undo item.
    /// </summary>
    private const string _undoClosedTabKey = "UndoClosedTab";

    /// <summary>
    /// The key of the accessible name of the list of tabs.
    /// </summary>
    private const string _tabListNameKey = "TabListName";

    /// <summary>
    /// The key of the accessible name of the plus.
    /// </summary>
    private const string _newTabButtonNameKey = "NewTabButtonName";

    /// <summary>
    /// The key of the accessible name of a tab's close button.
    /// </summary>
    private const string _closeTabButtonNameKey = "CloseTabButtonName";

    /// <summary>
    /// The key of the accessible name of the language button.
    /// </summary>
    private const string _languageButtonNameKey = "LanguageButtonName";

    /// <summary>
    /// The name of the picture of the app icon.
    /// </summary>
    private const string _appIconName = "icon.ico";

    /// <summary>
    /// The folder of the flag pictures, with the / that ends it.
    /// </summary>
    private const string _flagFolder = "Flags/";

    /// <summary>
    /// The ending of the name of each flag picture.
    /// </summary>
    private const string _flagEnding = ".png";

    /// <summary>
    /// The shell's tab strip.
    /// </summary>
    private readonly ITabStrip _strip;

    /// <summary>
    /// The interface texts in the selected language.
    /// </summary>
    private readonly ILocalizedTexts _texts;

    /// <summary>
    /// The character of each symbol.
    /// </summary>
    private readonly ISymbolCharacters _symbols;

    /// <summary>
    /// The content of each entry still in the strip, made the first time it is asked for.
    /// </summary>
    private readonly Dictionary<StripEntry, Element> _contents = [];

    /// <summary>
    /// What puts the texts in the current language into the content of each entry still in the strip.
    /// </summary>
    private readonly Dictionary<StripEntry, Action> _showEntryTexts = [];

    /// <summary>
    /// What stops the content of each tab entry still in the strip from following its tab.
    /// </summary>
    private readonly Dictionary<StripEntry, Action> _stopFollowingTab = [];

    /// <summary>
    /// Builds the header of <paramref name="shell"/> with the texts of <paramref name="texts"/> and the characters of
    /// <paramref name="symbols"/>.
    /// </summary>
    public HeaderTree(IShellViewModel shell, ILocalizedTexts texts, ISymbolCharacters symbols) {
        _strip = shell.TabStrip;
        _texts = texts;
        _symbols = symbols;
        LanguageButton = NewLanguageButton(shell.LanguageSelector);
        SettingsButton = new(() => shell.OpenSettingsCommand.Execute(null)) {
            Role = ElementRole.FlatButton,
            Content = new SymbolElement { Character = symbols.Settings },
        };
        Strip = new(_strip, ContentOf) {
            Leading = new PictureElement { Role = ElementRole.AppIcon, Name = _appIconName },
            Trailing = new ContainerElement { Role = ElementRole.Toolbar, Children = [LanguageButton, SettingsButton] },
        };
        ShowTexts();
        _strip.Changed += (_, _) => ForgetLeftEntries();
        texts.LanguageChanged += (_, _) => ShowTexts();
    }

    /// <summary>
    /// The tab strip. Its <see cref="StripElement.Trailing"/> holds <see cref="LanguageButton"/> and
    /// <see cref="SettingsButton"/>.
    /// </summary>
    public StripElement Strip { get; }

    /// <summary>
    /// The button with the flag of the current language and a chevron, whose list shows a row per language.
    /// </summary>
    public ButtonElement LanguageButton { get; }

    /// <summary>
    /// The pop-up lists of the header's buttons: the list of <see cref="LanguageButton"/>.
    /// </summary>
    public IReadOnlyList<PopUpListElement> PopUpLists => [LanguageButton.PopUp!];

    /// <summary>
    /// The button with the gear, which opens the Settings page.
    /// </summary>
    public ButtonElement SettingsButton { get; }

    /// <summary>
    /// The content of <paramref name="entry"/>, the same element each time while the entry is in the strip.
    /// </summary>
    private Element ContentOf(StripEntry entry) =>
        _contents.TryGetValue(entry, out Element? content) ? content : _contents[entry] = NewContent(entry);

    /// <summary>
    /// New content for <paramref name="entry"/>: a tab's, an Undo item's or the plus's.
    /// </summary>
    private Element NewContent(StripEntry entry) => entry switch {
        { Tab: { } tab } => TabContent(entry, tab),
        { Kind: StripEntryKind.ClosedTab } => UndoItemContent(entry),
        _ => PlusContent(entry),
    };

    /// <summary>
    /// The tab of <paramref name="tab"/>, whose symbol and title follow it while <paramref name="entry"/> is in the
    /// strip, and beside it the close button, which a press activates and whose activation goes to the strip as a press
    /// on the close button of the entry.
    /// </summary>
    private ContainerElement TabContent(StripEntry entry, ITabViewModel tab) {
        SymbolElement symbol = new() { Character = _symbols.TabCharacter(tab) };
        TextElement title = new() { Text = tab.Title };

        void FollowTab(object? sender, PropertyChangedEventArgs change) {
            symbol.Character = _symbols.TabCharacter(tab);
            title.Text = tab.Title;
        }

        tab.PropertyChanged += FollowTab;
        _stopFollowingTab[entry] = () => tab.PropertyChanged -= FollowTab;
        ButtonElement close = new(() => _strip.PressCloseButton(entry)) {
            Role = ElementRole.SmallFlatButton,
            ActivatesOnPress = true,
            Content = new SymbolElement { Role = ElementRole.SmallSymbol, Character = _symbols.Dismiss },
        };
        FollowTexts(entry, () => close.AccessibleName = _texts[_closeTabButtonNameKey]);
        return Row(ElementRole.Plain, Row(ElementRole.Tab, symbol, title), close);
    }

    /// <summary>
    /// The Undo symbol and the word Undo of the Undo item of <paramref name="entry"/>.
    /// </summary>
    private ContainerElement UndoItemContent(StripEntry entry) {
        TextElement text = new();
        FollowTexts(entry, () => text.Text = _texts[_undoClosedTabKey]);
        return Row(ElementRole.StripButton, new SymbolElement { Character = _symbols.ArrowUndo }, text);
    }

    /// <summary>
    /// The Add symbol of the plus of <paramref name="entry"/>.
    /// </summary>
    private SymbolElement PlusContent(StripEntry entry) {
        SymbolElement plus = new() { Role = ElementRole.StripButton, Character = _symbols.Add };
        FollowTexts(entry, () => plus.AccessibleName = _texts[_newTabButtonNameKey]);
        return plus;
    }

    /// <summary>
    /// The language button of <paramref name="selector"/>: the flag of the current language, which follows it, and a
    /// chevron. Activating it opens the list of the selector's rows at its right edge, and a pick there chooses the
    /// row's language.
    /// </summary>
    private ButtonElement NewLanguageButton(ILanguageSelectorViewModel selector) {
        PictureElement flag = new() { Role = ElementRole.Flag, Name = FlagName(selector.CurrentChoice.CountryCode) };
        selector.PropertyChanged += (_, _) => flag.Name = FlagName(selector.CurrentChoice.CountryCode);
        PopUpListElement list = new(index => selector.ChooseCommand.Execute(selector.Rows[index].Choice)) {
            Items = [.. selector.Rows.Select(LanguageItem)],
            Alignment = PopUpAlignment.Right,
        };
        return new(list.Open) {
            Content = Row(ElementRole.Plain, flag,
                new SymbolElement { Role = ElementRole.SmallSymbol, Character = _symbols.ChevronDown }),
            PopUp = list,
        };
    }

    /// <summary>
    /// The item of <paramref name="row"/>: a check mark shown while the row is the current one, the flag and the
    /// name.
    /// </summary>
    private ContainerElement LanguageItem(LanguageRow row) {
        SymbolElement mark = new() { Role = ElementRole.Mark, Character = _symbols.Checkmark, IsShown = row.IsCurrent };
        row.PropertyChanged += (_, _) => mark.IsShown = row.IsCurrent;
        return Row(ElementRole.Plain, mark,
            new PictureElement { Role = ElementRole.Flag, Name = FlagName(row.CountryCode) },
            new TextElement { Text = row.Name });
    }

    /// <summary>
    /// Forgets the content of each entry that has left the strip, and stops that content following its tab.
    /// </summary>
    private void ForgetLeftEntries() => _contents.Keys.Except(_strip.Entries).ToList().ForEach(entry => {
        _contents.Remove(entry);
        _showEntryTexts.Remove(entry);

        if (_stopFollowingTab.Remove(entry, out Action? stopFollowing)) {
            stopFollowing();
        }
    });

    /// <summary>
    /// Runs <paramref name="showTexts"/>, which puts texts in the current language into the content of
    /// <paramref name="entry"/>, now and after each change of the language while the entry is in the strip.
    /// </summary>
    private void FollowTexts(StripEntry entry, Action showTexts) {
        showTexts();
        _showEntryTexts[entry] = showTexts;
    }

    /// <summary>
    /// Puts the texts in the current language into the header: the accessible names of the list of tabs, the language
    /// button and the settings button, and the texts of each entry of the strip.
    /// </summary>
    private void ShowTexts() {
        Strip.AccessibleName = _texts[_tabListNameKey];
        LanguageButton.AccessibleName = _texts[_languageButtonNameKey];
        SettingsButton.AccessibleName = _texts[AppPage.Settings.NameKey];
        _showEntryTexts.Values.ToList().ForEach(static showTexts => showTexts());
    }

    /// <summary>
    /// The name of the flag picture of <paramref name="countryCode"/>.
    /// </summary>
    private static string FlagName(string countryCode) => _flagFolder + countryCode + _flagEnding;

    /// <summary>
    /// A container in the look of <paramref name="role"/> that puts <paramref name="children"/> side by side.
    /// </summary>
    private static ContainerElement Row(ElementRole role, params Element[] children) =>
        new() { Role = role, Direction = ContainerDirection.Horizontal, Children = children };
}