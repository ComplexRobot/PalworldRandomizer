using PalworldRandomizer.Presentation.Elements.Tree;
using PalworldRandomizer.Presentation.Localization;
using PalworldRandomizer.Presentation.ViewModels;

namespace PalworldRandomizer.Windows;

/// <summary>
/// Planted faults of the rule layers: names of presentation that a UI may not name.
/// </summary>
internal static class LayerTrialNames {
    /// <summary>
    /// The names of a view model, a page, the texts and a class that fills the window's tree.
    /// </summary>
    public static string[] Names =>
        [nameof(IShellViewModel), nameof(AppPage), nameof(ILocalizedTexts), nameof(WindowTree)];
}