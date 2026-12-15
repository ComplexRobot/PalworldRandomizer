using System.ComponentModel;
using PalworldRandomizer.Presentation.ViewModels;

namespace PalworldRandomizer.Linux;

/// <summary>
/// A page that shows only its title, drawn from an <see cref="ITitlePageViewModel"/>.
/// </summary>
internal sealed class TitlePageView : IPageView {
    /// <summary>
    /// The style sheet's class of the title.
    /// </summary>
    private const string TitleClass = "title-page";

    /// <summary>
    /// Shows the title of <paramref name="page"/> and follows its changes.
    /// </summary>
    public TitlePageView(ITitlePageViewModel page) {
        Page = page;
        TitleLabel = PageLabel.NewWrapping(page.Title);
        TitleLabel.AddCssClass(TitleClass);
        page.PropertyChanged += OnPageChanged;
    }

    /// <inheritdoc/>
    public Gtk.Widget Widget => TitleLabel;

    /// <summary>
    /// The page shown.
    /// </summary>
    private ITitlePageViewModel Page { get; }

    /// <summary>
    /// The label of the page's title.
    /// </summary>
    private Gtk.Label TitleLabel { get; }

    /// <summary>
    /// Stops following the page.
    /// </summary>
    public void Dispose() => Page.PropertyChanged -= OnPageChanged;

    /// <summary>
    /// Shows the page's title again when the page reports a change of it.
    /// </summary>
    private void OnPageChanged(object? sender, PropertyChangedEventArgs change) {
        if (change.PropertyName == nameof(ITitlePageViewModel.Title)) {
            TitleLabel.SetText(Page.Title);
        }
    }
}