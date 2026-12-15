using System.IO;
using System.Windows;
using System.Windows.Media;
using System.Windows.Shell;
using PalworldRandomizer.Presentation.Localization;

namespace PalworldRandomizer.Windows;

/// <summary>
/// The app's window. Its content reaches up into the title area, where Windows draws the minimize, maximize and close
/// buttons over it. Its text is in Inter, its title is the text <see cref="TitleKey"/> in the selected language, and
/// it holds the Fluent symbol font as the resource <see cref="SymbolFontKey"/>. Both fonts load from the files in the
/// folder <see cref="FontFolder"/> beside the executable.
/// </summary>
internal sealed class MainWindow : Window {
    /// <summary>
    /// The height of the title area at the top of the window's content.
    /// </summary>
    public const double TitleAreaHeight = 36;

    /// <summary>
    /// The key of the Fluent symbol font among the window's resources.
    /// </summary>
    public const string SymbolFontKey = "SymbolFont";

    /// <summary>
    /// The key of the window's title among the interface texts.
    /// </summary>
    private const string TitleKey = "WindowTitle";

    /// <summary>
    /// The folder beside the executable that holds the font files and their licenses.
    /// </summary>
    private const string FontFolder = "Fonts";

    /// <summary>
    /// The family name of Inter in the files of <see cref="FontFolder"/>.
    /// </summary>
    private const string InterFamily = "./#Inter";

    /// <summary>
    /// The family name of the Fluent symbol font in the files of <see cref="FontFolder"/>.
    /// </summary>
    private const string SymbolFamily = "./#FluentSystemIcons-Regular";

    /// <summary>
    /// Sets the fonts, the title, which follows the selected language, and the frame that lets the content reach into
    /// the title area.
    /// </summary>
    /// <param name="texts">The interface texts in the selected language.</param>
    public MainWindow(ILocalizedTexts texts) {
        Uri fonts = new(Path.Combine(AppContext.BaseDirectory, FontFolder) + Path.DirectorySeparatorChar);
        FontFamily = new(fonts, InterFamily);
        Resources[SymbolFontKey] = new FontFamily(fonts, SymbolFamily);
        Title = texts[TitleKey];
        texts.LanguageChanged += (_, _) => Title = texts[TitleKey];
        WindowChrome.SetWindowChrome(this, new() {
            CaptionHeight = TitleAreaHeight,
            GlassFrameThickness = new(0, TitleAreaHeight, 0, 0),
            UseAeroCaptionButtons = true,
        });
    }
}