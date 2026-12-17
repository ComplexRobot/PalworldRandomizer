using System.IO;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Documents;
using System.Windows.Media;
using System.Windows.Shell;
using PalworldRandomizer.Presentation.Strip;

namespace PalworldRandomizer.Wpf;

/// <summary>
/// The app's window. Its content reaches up into the title area, with the <see cref="WindowControls"/> laid over the
/// right end of the title area and the <see cref="ResizeEdges"/> over all of it while it is not maximized. It takes its
/// background from the Fluent theme, and keeps its content inside the screen while it is maximized. Its text is in
/// Inter at <see cref="_textSize"/>, and it holds the Fluent symbol font as the resource <see cref="SymbolFontKey"/>.
/// Both fonts load from the files in the folder <see cref="_fontFolder"/> beside the executable. It tells the tab strip
/// whether it is maximized, and maximizes or makes itself normal when the strip sets it.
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
    private const double _textSize = 14;

    /// <summary>
    /// The folder beside the executable that holds the font files and their licenses.
    /// </summary>
    private const string _fontFolder = "Fonts";

    /// <summary>
    /// The family name of Inter in the files of <see cref="_fontFolder"/>.
    /// </summary>
    private const string _interFamily = "./#Inter";

    /// <summary>
    /// The family name of the Fluent symbol font in the files of <see cref="_fontFolder"/>.
    /// </summary>
    private const string _symbolFamily = "./#FluentSystemIcons-Regular";

    /// <summary>
    /// The resource of the window's background in the Fluent theme.
    /// </summary>
    private const string _backgroundKey = "WindowBackground";

    /// <summary>
    /// The name of the <see cref="ResizeEdges"/> in the window's template.
    /// </summary>
    private const string _resizeEdgesName = "ResizeEdges";

    /// <summary>
    /// Sets the fonts, the background, the template that lays the window controls over the content and the frame
    /// that lets the content reach into the title area, and keeps the content inside the screen from now on.
    /// </summary>
    public MainWindow() {
        Uri fonts = new(Path.Combine(AppContext.BaseDirectory, _fontFolder) + Path.DirectorySeparatorChar);
        FontFamily = new(fonts, _interFamily);
        FontSize = _textSize;
        Resources[SymbolFontKey] = new FontFamily(fonts, _symbolFamily);
        SetResourceReference(BackgroundProperty, _backgroundKey);
        Template = HostTemplate();
        WindowChrome.SetWindowChrome(this, new() {
            CaptionHeight = TitleAreaHeight,
            UseAeroCaptionButtons = false,
        });
        StateChanged += (_, _) => KeepContentOnScreen();
        DpiChanged += (_, _) => KeepContentOnScreen();
    }

    /// <summary>
    /// The window's template: a frame with the window's background and padding around the content, with the
    /// <see cref="WindowControls"/> laid over it as high as the title area and in the Fluent symbol font, and the
    /// <see cref="ResizeEdges"/> over both, hidden while the window is maximized.
    /// </summary>
    private static ControlTemplate HostTemplate() {
        FrameworkElementFactory layers = new(typeof(Grid));
        layers.AppendChild(new FrameworkElementFactory(typeof(ContentPresenter)));
        FrameworkElementFactory controls = new(typeof(WindowControls));
        controls.SetValue(HeightProperty, TitleAreaHeight);
        controls.SetResourceReference(TextElement.FontFamilyProperty, SymbolFontKey);
        layers.AppendChild(controls);
        FrameworkElementFactory edges = new(typeof(ResizeEdges)) { Name = _resizeEdgesName };
        layers.AppendChild(edges);
        FrameworkElementFactory adorners = new(typeof(AdornerDecorator));
        adorners.AppendChild(layers);
        FrameworkElementFactory frame = new(typeof(Border));
        frame.SetValue(Border.BackgroundProperty, new TemplateBindingExtension(BackgroundProperty));
        frame.SetValue(Border.PaddingProperty, new TemplateBindingExtension(PaddingProperty));
        frame.AppendChild(adorners);
        return new(typeof(MainWindow)) {
            VisualTree = frame,
            Triggers = {
                new Trigger {
                    Property = WindowStateProperty,
                    Value = WindowState.Maximized,
                    Setters = { new Setter(VisibilityProperty, Visibility.Collapsed, _resizeEdgesName) },
                },
            },
        };
    }

    /// <summary>
    /// Pads the content by the <see cref="MaximizedFrame"/> while the window is maximized, where the window reaches
    /// past each edge of the screen by that frame, and by nothing otherwise.
    /// </summary>
    private void KeepContentOnScreen() =>
        Padding = WindowState == WindowState.Maximized ? MaximizedFrame.Of(this) : new();

    /// <inheritdoc/>
    bool IMaximizableWindow.IsMaximized {
        get => WindowState == WindowState.Maximized;
        set => WindowState = value ? WindowState.Maximized : WindowState.Normal;
    }
}