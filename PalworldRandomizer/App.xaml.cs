using System.IO;
using System.Reflection;
using System.Runtime.ExceptionServices;
using System.Windows;
using System.Windows.Input;
using System.Windows.Threading;
using PalworldRandomizer.Randomizer;
using PalworldRandomizer.Serializer;
using PalworldRandomizer.Window;

namespace PalworldRandomizer;

/// <summary>
/// The application. Checks the installation folder at startup, loads the game data, opens the windows, and logs and
/// shows unhandled exceptions.
/// </summary>
public partial class App : Application {
    /// <summary>
    /// <see langword="true"/> once the installation folder check has passed. From then on, closing the settings window
    /// hides it instead of shutting the app down.
    /// </summary>
    public static bool InstallationFolderVerified { get; private set; } = false;

    /// <summary>
    /// Handles exceptions left unhandled on the UI thread. Logs the exception, shows its message in an error box
    /// (the inner exception's message for a <see cref="TargetInvocationException"/>), and marks it handled so the app
    /// keeps running.
    /// </summary>
    private void Application_DispatcherUnhandledException(object sender,
        DispatcherUnhandledExceptionEventArgs eventArgs) {
        UAssetData.LogException(eventArgs.Exception);

        try {
            Exception exception = eventArgs.Exception is TargetInvocationException invocationException
                ? invocationException.InnerException ?? eventArgs.Exception
                : eventArgs.Exception;
#if DEBUG
            string message = exception.ToString();
            Console.WriteLine(message[..message.TakeWhile(x => x != '\n').Count()]);
#endif
            MessageBox.Show(exception.Message, "Error", MessageBoxButton.OK, MessageBoxImage.Error);
        } catch (Exception e) {
            UAssetData.LogException(e);
        }

        eventArgs.Handled = true;
    }

    /// <summary>
    /// Handles the startup event. Creates the settings window, which shuts the app down when it is closed before the
    /// installation folder check has passed, and runs that check.
    /// </summary>
    private void Application_Startup(object sender, StartupEventArgs e)
        => Dispatcher.BeginInvoke(DispatcherPriority.Send, () => {
            SettingsPage settingsPage = new();
            AppWindow settingsWindow = new(() => settingsPage) {
                Title = "Settings",
                Topmost = true,
                Width = 800,
                Height = 200
            };
            settingsWindow.Closing += (sender, e) => {
                if (InstallationFolderVerified) {
                    settingsWindow.HideClean();
                    e.Cancel = true;
                } else {
                    Shutdown();
                }
            };
            VerifyInstallationFolder(settingsWindow);
        });

    /// <summary>
    /// Runs the installation folder check unless it has already passed: loads the installation folder from the config
    /// into the settings page and checks it. When it passes, hides the settings window and starts loading the game
    /// data. When it fails, shows <paramref name="settingsWindow"/>.
    /// </summary>
    public void VerifyInstallationFolder(AppWindow settingsWindow) {
        if (InstallationFolderVerified) {
            return;
        }

        string installationDirectory = SharedWindow.GetConfig().InstallationDirectory;
        SettingsPage.Instance.installationFolderTextbox.Text = installationDirectory;

        if (UAssetData.VerifyInstallationFolder(installationDirectory)) {
            InstallationFolderVerified = true;
            ((AppWindow)SettingsPage.Instance.Parent)?.HideClean();
            Initialize();
        } else {
            settingsWindow.ShowClean();
        }
    }

    /// <summary>
    /// Queues the game data loading and the creation of the pal spawn editor window on the dispatcher at background
    /// priority, opens the main window, and hooks the shared input handlers. The loading stores the asset and game
    /// versions in the config once the resource and icon files are written. An exception while loading is rethrown
    /// on the dispatcher, where <see cref="Application_DispatcherUnhandledException"/> reports it.
    /// </summary>
    private void Initialize() {
        DispatcherOperation dataOperation = Dispatcher.BeginInvoke(DispatcherPriority.Background, async () =>
        {
            try {
                ConfigData config = SharedWindow.GetConfig();
                await using var fileProvider = await UAssetData.Initialize(config.GameVersion, config.AssetVersion,
                    config.AutoReplaceOldFiles);
                config.AssetVersion = UAssetData.ASSET_VERSION;
                config.GameVersion = UAssetData.GameVersion;
                SharedWindow.SaveConfig(config);
                Data.Initialize(fileProvider);
                Randomize.Initialize();

                fileProvider.PostMount();

                Randomize.RestoreBackup();
                PalSpawnPage palSpawnpage = new();
                AppWindow palSpawnWindow = new(() => palSpawnpage) { Title = "Pal Spawn Editor" };
                palSpawnpage.ParentWindow = palSpawnWindow;
                palSpawnWindow.Closing += (sender, e) =>
                {
                    palSpawnWindow.HideClean();
                    e.Cancel = true;
                };
            } catch (Exception e) {
                await Dispatcher.BeginInvoke(() => ExceptionDispatchInfo.Capture(e).Throw());
            }
        });
        Dispatcher.BeginInvoke(DispatcherPriority.Send, () => {
            MainWindow = new AppWindow(() => new MainPage(dataOperation)) {
                Title = "Palworld Randomizer",
                Width = 1280,
                Height = 800
            };
            MainWindow.Closed += (sender, e) => Shutdown();
            ((AppWindow)MainWindow).ShowClean();
        });
        InputManager.Current.PreNotifyInput += SharedWindow.PreNotifyInput;
        InputManager.Current.PostNotifyInput += SharedWindow.PostNotifyInput;
    }

    /// <summary>
    /// Handles the exit event. Saves the spawn backup when the spawn editor exists and, when the main page exists,
    /// stores its options in the config and saves or deletes the auto-restore template. Exceptions are logged.
    /// </summary>
    private void Application_Exit(object sender, ExitEventArgs e) {
        try {
            PalSpawnPage.Instance?.SaveBackup();

            if (MainPage.Instance == null) {
                return;
            }

            ConfigData config = SharedWindow.GetConfig();
            config.AutoRestoreTemplate = MainPage.Instance.autoSaveTemplate.IsChecked == true;
            config.OutputLog = MainPage.Instance.outputLog.IsChecked == true;
            SharedWindow.SaveConfig(config);

            if (config.AutoRestoreTemplate) {
                MainPage.Instance.ValidateFormData();
                MainPage.SaveTemplate(MainPage.Instance.ReadFormData(),
                    UAssetData.AppDataPath(MainPage.AUTO_TEMPLATE_FILENAME));
            } else {
                File.Delete(UAssetData.AppDataPath(MainPage.AUTO_TEMPLATE_FILENAME));
            }
        } catch (Exception exception) {
            UAssetData.LogException(exception);
        }
    }
}