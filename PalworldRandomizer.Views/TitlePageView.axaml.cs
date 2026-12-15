using Avalonia.Controls;

namespace PalworldRandomizer.Views;

/// <summary>
/// A page that shows only its title, shown from an <see cref="Presentation.ViewModels.ITitlePageViewModel"/>.
/// </summary>
public partial class TitlePageView : UserControl {
    /// <summary>
    /// Loads the markup in <c>TitlePageView.axaml</c>.
    /// </summary>
    public TitlePageView() => InitializeComponent();
}