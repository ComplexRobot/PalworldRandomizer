using Avalonia;
using Avalonia.Controls.ApplicationLifetimes;
using Avalonia.Markup.Xaml;
using PalworldRandomizer.Views;

namespace PalworldRandomizer;

/// <summary>
/// The Avalonia application shared by the desktop and browser hosts.
/// </summary>
public partial class App : Application {
    /// <summary>
    /// Loads the markup in <c>App.axaml</c>.
    /// </summary>
    public override void Initialize() => AvaloniaXamlLoader.Load(this);

    /// <summary>
    /// Opens the <see cref="MainWindow"/> on desktop, or shows the <see cref="MainView"/> in the browser.
    /// </summary>
    public override void OnFrameworkInitializationCompleted() {
        if (ApplicationLifetime is IClassicDesktopStyleApplicationLifetime desktop) {
            desktop.MainWindow = new MainWindow();
        } else if (ApplicationLifetime is ISingleViewApplicationLifetime singleView) {
            singleView.MainView = new MainView();
        }

        base.OnFrameworkInitializationCompleted();
    }
}