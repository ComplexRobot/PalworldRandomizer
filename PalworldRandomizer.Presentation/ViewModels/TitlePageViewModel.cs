using PalworldRandomizer.Localization;

namespace PalworldRandomizer.Presentation.ViewModels;

/// <summary>
/// A page that shows only the title of <paramref name="appPage"/>, in the language of <paramref name="texts"/>.
/// </summary>
public sealed class TitlePageViewModel(ITexts texts, AppPage appPage)
    : PageViewModel(texts, appPage.NameKey, appPage.Symbol, appPage), ITitlePageViewModel;