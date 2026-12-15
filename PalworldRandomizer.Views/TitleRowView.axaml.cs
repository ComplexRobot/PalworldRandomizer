using Avalonia.Controls;

namespace PalworldRandomizer.Views;

/// <summary>
/// The title row under the tab strip, shown from an <see cref="Presentation.ViewModels.IShellViewModel"/>.
/// </summary>
public partial class TitleRowView : UserControl {
    /// <summary>
    /// Loads the markup in <c>TitleRowView.axaml</c>.
    /// </summary>
    public TitleRowView() => InitializeComponent();
}