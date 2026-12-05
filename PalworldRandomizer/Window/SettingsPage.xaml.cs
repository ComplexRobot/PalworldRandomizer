using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using Microsoft.Win32;
using PalworldRandomizer.Serializer;

namespace PalworldRandomizer.Window;

/// <summary>The page of the settings window, where the user picks the Palworld installation folder.</summary>
public partial class SettingsPage : Grid {
    /// <summary>The page created last. Set by the constructor.</summary>
    public static SettingsPage Instance { get; private set; } = null!;

    /// <summary>Builds the page and stores it in <see cref="Instance"/>.</summary>
    public SettingsPage() {
        Instance = this;
        InitializeComponent();
    }

    /// <summary>
    /// Asks for the Palworld installation folder. When the user picks one, shows it in the text box, saves it to the
    /// config and has the app verify the installation folder again.
    /// </summary>
    private void OpenInstallationFolder() {
        OpenFolderDialog openDialog = new()
        {
            InitialDirectory = UAssetData.InstallationDirectory
        };

        if (openDialog.ShowDialog() == true && openDialog.FolderName != string.Empty) {
            installationFolderTextbox.Text = UAssetData.InstallationDirectory = openDialog.FolderName;
            ConfigData config = SharedWindow.GetConfig();
            config.InstallationDirectory = UAssetData.InstallationDirectory;
            SharedWindow.SaveConfig(config);
            ((App)Application.Current).VerifyInstallationFolder((AppWindow)Parent);
        }
    }

    /// <summary>Opens the folder dialog.</summary>
    private void InstallationFolderButton_Click(object sender, RoutedEventArgs e) => OpenInstallationFolder();

    /// <summary>
    /// Takes the focus away from the text box and opens the folder dialog, so the path cannot be typed in.
    /// </summary>
    private void InstallationFolderTextBox_GotFocus(object sender, RoutedEventArgs e) {
        Keyboard.ClearFocus();
        OpenInstallationFolder();
    }
}