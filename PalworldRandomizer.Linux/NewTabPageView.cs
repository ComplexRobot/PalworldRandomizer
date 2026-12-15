using System.ComponentModel;
using PalworldRandomizer.Presentation.Localization;
using PalworldRandomizer.Presentation.Symbols;
using PalworldRandomizer.Presentation.ViewModels;

namespace PalworldRandomizer.Linux;

/// <summary>
/// The New Tab page, drawn from an <see cref="INewTabPageViewModel"/>: a search box, and under it one large button
/// for each page of the app that the search matches, with the page's symbol, its name and a line of description under
/// the name. When no page matches, a line of text says so where the buttons were.
/// </summary>
internal sealed class NewTabPageView : IPageView {
    /// <summary>
    /// The key of the text the empty search box shows.
    /// </summary>
    private const string SearchHintKey = "SearchPagesHint";

    /// <summary>
    /// The key of the text shown when no page matches the search.
    /// </summary>
    private const string NoMatchKey = "NoMatchingPages";

    /// <summary>
    /// The space between the search box and the buttons.
    /// </summary>
    private const int ContentSpacing = 16;

    /// <summary>
    /// The space between two buttons.
    /// </summary>
    private const int ChoiceSpacing = 8;

    /// <summary>
    /// The space between a button's symbol and its texts.
    /// </summary>
    private const int ChoiceColumnSpacing = 16;

    /// <summary>
    /// The space between a button's name and its description.
    /// </summary>
    private const int ChoiceLineSpacing = 2;

    /// <summary>
    /// No space between the children of a box: the buttons and the text for no match, which take the same place, or
    /// the one child of the box that caps the content's width.
    /// </summary>
    private const int NoSpacing = 0;

    /// <summary>
    /// The widest the search box and the buttons grow.
    /// </summary>
    private const double MaxContentWidth = 720;

    /// <summary>
    /// The factor of a constraint that makes a size or place of the content equal to the box's.
    /// </summary>
    private const double SameMultiplier = 1;

    /// <summary>
    /// The amount a constraint adds to the box's size or place for the content's.
    /// </summary>
    private const double NoOffset = 0;

    /// <summary>
    /// The style sheet's class of the box around the page's content.
    /// </summary>
    private const string ContentClass = "new-tab-page";

    /// <summary>
    /// The style sheet's class of a button.
    /// </summary>
    private const string ChoiceClass = "page-choice";

    /// <summary>
    /// The style sheet's class of a button's symbol.
    /// </summary>
    private const string ChoiceSymbolClass = "page-choice-symbol";

    /// <summary>
    /// The style sheet's class of a button's name.
    /// </summary>
    private const string ChoiceNameClass = "page-choice-name";

    /// <summary>
    /// The style sheet's class of a button's description.
    /// </summary>
    private const string ChoiceDescriptionClass = "page-choice-description";

    /// <summary>
    /// Shows <paramref name="page"/> with the texts of <paramref name="texts"/> and the symbols of
    /// <paramref name="symbolCharacters"/>, and follows the changes of the page and of the language.
    /// </summary>
    public NewTabPageView(INewTabPageViewModel page, ILocalizedTexts texts, ISymbolCharacters symbolCharacters) {
        Page = page;
        Texts = texts;
        SymbolCharacters = symbolCharacters;
        Choices = ChoiceButtons();
        Widget = Scroller(Content());
        SearchBox.SetText(page.SearchText);
        SearchBox.OnChanged += (_, _) => Page.SearchText = SearchBox.GetText();
        NoMatchText.SetVisible(page.NoPageMatches);
        ShowTexts();
        page.PropertyChanged += OnPageChanged;
        texts.LanguageChanged += OnLanguageChanged;
    }

    /// <inheritdoc/>
    public Gtk.Widget Widget { get; }

    /// <summary>
    /// The page shown.
    /// </summary>
    private INewTabPageViewModel Page { get; }

    /// <summary>
    /// The interface texts in the selected language.
    /// </summary>
    private ILocalizedTexts Texts { get; }

    /// <summary>
    /// The characters of the symbols in the Fluent symbol font.
    /// </summary>
    private ISymbolCharacters SymbolCharacters { get; }

    /// <summary>
    /// The search box.
    /// </summary>
    private Gtk.Entry SearchBox { get; } = Gtk.Entry.New();

    /// <summary>
    /// The place of the buttons and of the text for no match.
    /// </summary>
    private Gtk.Box Results { get; } = Gtk.Box.New(Gtk.Orientation.Vertical, NoSpacing);

    /// <summary>
    /// The text that says that no page matches the search.
    /// </summary>
    private Gtk.Label NoMatchText { get; } = PageLabel.NewWrapping(string.Empty);

    /// <summary>
    /// The buttons of the pages that match the search.
    /// </summary>
    private Gtk.Box Choices { get; set; }

    /// <summary>
    /// Stops following the page and the language.
    /// </summary>
    public void Dispose() {
        Page.PropertyChanged -= OnPageChanged;
        Texts.LanguageChanged -= OnLanguageChanged;
    }

    /// <summary>
    /// <paramref name="content"/> in a box that scrolls it up and down.
    /// </summary>
    private static Gtk.ScrolledWindow Scroller(Gtk.Widget content) {
        var scroller = Gtk.ScrolledWindow.New();
        scroller.SetPolicy(Gtk.PolicyType.Never, Gtk.PolicyType.Automatic);
        scroller.SetVexpand(true);
        scroller.SetChild(content);
        return scroller;
    }

    /// <summary>
    /// <paramref name="content"/> in a box that gives it the box's width up to <see cref="MaxContentWidth"/>, centered,
    /// and its height, by the constraints of GTK's constraint layout.
    /// </summary>
    private static Gtk.Box Capped(Gtk.Widget content) {
        var layout = Gtk.ConstraintLayout.New();
        var box = Gtk.Box.New(Gtk.Orientation.Vertical, NoSpacing);
        box.AddCssClass(ContentClass);
        box.SetLayoutManager(layout);
        box.Append(content);
        List<Gtk.Constraint> constraints = [
            Gtk.Constraint.NewConstant(content, Gtk.ConstraintAttribute.Width, Gtk.ConstraintRelation.Le,
                MaxContentWidth, (int)Gtk.ConstraintStrength.Required),
            SameAsBox(content, Gtk.ConstraintAttribute.Width, Gtk.ConstraintStrength.Strong),
            SameAsBox(content, Gtk.ConstraintAttribute.CenterX, Gtk.ConstraintStrength.Required),
            SameAsBox(content, Gtk.ConstraintAttribute.Top, Gtk.ConstraintStrength.Required),
            SameAsBox(content, Gtk.ConstraintAttribute.Bottom, Gtk.ConstraintStrength.Required),
        ];
        constraints.ForEach(layout.AddConstraint);
        return box;
    }

    /// <summary>
    /// The constraint of <paramref name="strength"/> that <paramref name="attribute"/> of <paramref name="content"/>
    /// equals that of the box whose layout takes the constraint.
    /// </summary>
    private static Gtk.Constraint SameAsBox(
        Gtk.Widget content, Gtk.ConstraintAttribute attribute, Gtk.ConstraintStrength strength) =>
        Gtk.Constraint.New(
            content, attribute, Gtk.ConstraintRelation.Eq, null, attribute, SameMultiplier, NoOffset, (int)strength);

    /// <summary>
    /// The search box above the place of the buttons and of the text for no match, capped by <see cref="Capped"/>.
    /// </summary>
    private Gtk.Box Content() {
        Results.Append(Choices);
        Results.Append(NoMatchText);
        var content = Gtk.Box.New(Gtk.Orientation.Vertical, ContentSpacing);
        content.Append(SearchBox);
        content.Append(Results);
        return Capped(content);
    }

    /// <summary>
    /// The buttons of the pages that match the search, in the page's order.
    /// </summary>
    private Gtk.Box ChoiceButtons() {
        var buttons = Gtk.Box.New(Gtk.Orientation.Vertical, ChoiceSpacing);
        Page.MatchingPages.Select(ChoiceButton).ToList().ForEach(buttons.Append);
        return buttons;
    }

    /// <summary>
    /// The button of <paramref name="choice"/>: its symbol before its name and description. A click chooses the page.
    /// </summary>
    private Gtk.Button ChoiceButton(PageChoice choice) {
        var symbol = Gtk.Label.New(SymbolCharacters.PageChoiceCharacter(choice));
        symbol.AddCssClass(ChoiceSymbolClass);
        symbol.SetValign(Gtk.Align.Center);
        var row = Gtk.Box.New(Gtk.Orientation.Horizontal, ChoiceColumnSpacing);
        row.Append(symbol);
        row.Append(ChoiceTexts(choice));
        var button = Gtk.Button.New();
        button.AddCssClass(ChoiceClass);
        button.SetChild(row);
        button.OnClicked += (_, _) => Page.ChoosePageCommand.Execute(choice);
        return button;
    }

    /// <summary>
    /// The name of <paramref name="choice"/> above its description, taking the width beside the symbol.
    /// </summary>
    private static Gtk.Box ChoiceTexts(PageChoice choice) {
        Gtk.Label name = PageLabel.New(choice.Name);
        name.AddCssClass(ChoiceNameClass);
        Gtk.Label description = PageLabel.NewWrapping(choice.Description);
        description.AddCssClass(ChoiceDescriptionClass);
        var lines = Gtk.Box.New(Gtk.Orientation.Vertical, ChoiceLineSpacing);
        lines.SetHexpand(true);
        lines.Append(name);
        lines.Append(description);
        return lines;
    }

    /// <summary>
    /// Shows the buttons of the pages that match the search now, in place of the ones shown.
    /// </summary>
    private void ShowMatchingPages() {
        Results.Remove(Choices);
        Choices = ChoiceButtons();
        Results.Prepend(Choices);
    }

    /// <summary>
    /// Shows the search box's hint and the text for no match in the selected language.
    /// </summary>
    private void ShowTexts() {
        SearchBox.SetPlaceholderText(Texts[SearchHintKey]);
        NoMatchText.SetText(Texts[NoMatchKey]);
    }

    /// <summary>
    /// Shows the buttons again when the page reports a change of the matching pages, and shows or hides the text for
    /// no match when it reports a change of whether no page matches.
    /// </summary>
    private void OnPageChanged(object? sender, PropertyChangedEventArgs change) {
        if (change.PropertyName == nameof(INewTabPageViewModel.MatchingPages)) {
            ShowMatchingPages();
        } else if (change.PropertyName == nameof(INewTabPageViewModel.NoPageMatches)) {
            NoMatchText.SetVisible(Page.NoPageMatches);
        }
    }

    /// <summary>
    /// Shows the texts in the new language.
    /// </summary>
    private void OnLanguageChanged(object? sender, EventArgs change) => ShowTexts();
}