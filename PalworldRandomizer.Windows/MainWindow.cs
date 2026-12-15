using System.IO;
using System.Windows;
using System.Windows.Media;
using System.Windows.Shell;
using PalworldRandomizer.Presentation.Strip;

namespace PalworldRandomizer.Windows;

/// <summary>
/// The app's window. Its content reaches up into the title area, where Windows draws the minimize, maximize and close
/// buttons over it. Its text is in Inter at <see cref="TextSize"/>, and it holds the Fluent symbol font as the
/// resource <see cref="SymbolFontKey"/>. Both fonts load from the files in the folder <see cref="FontFolder"/> beside
/// the executable. It tells the tab strip whether it is maximized, and maximizes or makes itself normal when the strip
/// sets it.
/// </summary>
internal sealed class MainWindow : Window, IMaximizableWindow {
    /// <summary>
    /// The height of the title area at the top of the window's content.
    /// </summary>
    public const double TitleAreaHeight = 36;

    /// <summary>
    /// The key of the Fluent symbol font among the window's resources.
    /// </summary>
    public const string SymbolFontKey = "SymbolFont";

    /// <summary>
    /// The font size of the window's text, as in the Avalonia views.
    /// </summary>
    private const double TextSize = 14;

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
    /// Sets the fonts and the frame that lets the content reach into the title area.
    /// </summary>
    public MainWindow() {
        Uri fonts = new(Path.Combine(AppContext.BaseDirectory, FontFolder) + Path.DirectorySeparatorChar);
        FontFamily = new(fonts, InterFamily);
        FontSize = TextSize;
        Resources[SymbolFontKey] = new FontFamily(fonts, SymbolFamily);
        WindowChrome.SetWindowChrome(this, new() {
            CaptionHeight = TitleAreaHeight,
            GlassFrameThickness = new(0, TitleAreaHeight, 0, 0),
            UseAeroCaptionButtons = true,
        });
    }

    /// <inheritdoc/>
    bool IMaximizableWindow.IsMaximized {
        get => WindowState == WindowState.Maximized;
        set => WindowState = value ? WindowState.Maximized : WindowState.Normal;
    }
}