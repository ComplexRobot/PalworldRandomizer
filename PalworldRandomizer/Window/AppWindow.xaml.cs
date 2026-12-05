using System.Windows;
using System.Windows.Interop;

namespace PalworldRandomizer.Window;

/// <summary>
/// A top-level window whose content is created after the window has loaded. Shown with <see cref="ShowClean"/> and
/// hidden with <see cref="HideClean"/>.
/// </summary>
public partial class AppWindow : System.Windows.Window {
    /// <summary>
    /// Builds the window. Once it has loaded, the window moves to the position saved by
    /// <see cref="ShowClean"/>, turns on the dark title bar and then sets its content from
    /// <paramref name="contentSetter"/>.
    /// </summary>
    /// <param name="contentSetter">Creates the window content.</param>
    public AppWindow(Func<object> contentSetter) {
        Loaded += (sender, e) => {
            Left = initialX;
            Top = initialY;
            SharedWindow.EnableDarkMode(this);
            Dispatcher.BeginInvoke(() => Content = contentSetter());
        };
        InitializeComponent();
    }

    /// <summary>
    /// Left position saved by <see cref="ShowClean"/> before the first show and restored once the window has loaded.
    /// </summary>
    private double initialX = 0;
    /// <summary>
    /// Top position saved by <see cref="ShowClean"/> before the first show and restored once the window has loaded.
    /// </summary>
    private double initialY = 0;
    /// <summary>
    /// Shows the window. The first time, it creates the window handle, saves the position and shows the window
    /// at -20000, -20000, off screen, until it has loaded and moved back. Later calls restore it from
    /// minimized and put it back in the taskbar.
    /// </summary>
    public void ShowClean() {
        if (!IsLoaded) {
            new WindowInteropHelper(this).EnsureHandle();
            initialX = Left;
            initialY = Top;
            Left = -20000;
            Top = -20000;
            Show();
        } else {
            WindowState = WindowState.Normal;
            ShowInTaskbar = true;
        }
    }

    /// <summary>Hides the window by minimizing it and removing it from the taskbar.</summary>
    public void HideClean() {
        WindowState = WindowState.Minimized;
        ShowInTaskbar = false;
    }
}