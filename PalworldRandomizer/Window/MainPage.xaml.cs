using System.Diagnostics;
using System.IO;
using System.Numerics;
using System.Reflection;
using System.Runtime.ExceptionServices;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Controls.Primitives;
using System.Windows.Input;
using System.Windows.Media.Imaging;
using System.Windows.Threading;
using Microsoft.Win32;
using Newtonsoft.Json;
using PalworldRandomizer.Randomizer;
using PalworldRandomizer.Randomizer.PalSpawn;
using PalworldRandomizer.Serializer;

namespace PalworldRandomizer.Window;

/// <summary>
/// The page of the main window: the randomizer settings form, the buttons to generate, open the spawn editor and save
/// or apply templates, and the status bar.
/// </summary>
public partial class MainPage : Grid {
    /// <summary>
    /// Path, under the app data folder, of the template that is saved on exit and loaded on start when Auto-Restore
    /// Settings is checked.
    /// </summary>
    public static readonly string AUTO_TEMPLATE_FILENAME = @"Config\AutoSavedTemplate.json";
    /// <summary>The page created last. Set by the constructor.</summary>
    public static MainPage Instance { get; private set; } = null!;
    /// <summary>
    /// The values of the <see cref="GroupWeightMode"/> fields, the items of the Group Weight Mode combo box.
    /// </summary>
    public static readonly string[] GroupWeightModes = [.. typeof(GroupWeightMode)
        .GetFields(BindingFlags.Public | BindingFlags.Static)
        .Select(x => (string) x.GetValue(null)!)];
    /// <summary>
    /// The values of the <see cref="OverflowFixMode"/> fields, the items of the Int Overflow Fix combo box.
    /// </summary>
    public static readonly string[] OverflowFixModes = [.. typeof(OverflowFixMode)
        .GetFields(BindingFlags.Public | BindingFlags.Static)
        .Select(x => (string) x.GetValue(null)!)];
    /// <summary>The values of the <see cref="LevelScaleMode"/> fields, the items of the Scale Mode combo box.</summary>
    public static readonly string[] LevelScaleModes = [.. typeof(LevelScaleMode)
        .GetFields(BindingFlags.Public | BindingFlags.Static)
        .Select(x => (string) x.GetValue(null)!)];
    /// <summary>
    /// Builds the page and hides the form until <paramref name="dataOperation"/> has finished. Then it shows a
    /// random Pal icon and the version, selects the combo box defaults, applies the saved config and, when
    /// Auto-Restore Settings is on, restores the auto-saved template.
    /// </summary>
    /// <param name="dataOperation">The operation that loads the game data.</param>
    public MainPage(DispatcherOperation dataOperation) {
        Instance = this;
        InitializeComponent();
        form.Visibility = Visibility.Collapsed;
        testImage.Visibility = Visibility.Collapsed;
        statusBar.Text = "⌛ Initializing...";
        Dispatcher.BeginInvoke(DispatcherPriority.Input, () => {
            dataOperation.Wait();
            testImage.Source = new BitmapImage(new Uri(Data.PalIcon[Randomize.GetRandomPal()], UriKind.Absolute));
            Version assemblyVersion = Assembly.GetExecutingAssembly().GetName().Version!;
            version.Text =
                $"v{assemblyVersion.Major}.{assemblyVersion.Minor}"
                    + $"{(assemblyVersion.Build != 0 ? $".{assemblyVersion.Build}" : "")}";
            weightCustomMode.SelectedItem = GroupWeightMode.WeightMinimum;
            overflowFixMode.SelectedItem = OverflowFixMode.Dynamic;
            levelScaleMode.SelectedItem = LevelScaleMode.BothLevels;
            ConfigData config = SharedWindow.GetConfig();
            autoSaveTemplate.IsChecked = config.AutoRestoreTemplate;
            outputLog.IsChecked = config.OutputLog;
            Randomize.AutoSaveRestoreBackups = config.AutoSaveRestoreBackups;
            Randomize.AutoSaveGenerationData = config.AutoSaveGenerationData;

            if (config.AutoRestoreTemplate) {
                FormData? template = LoadTemplate(UAssetData.AppDataPath(AUTO_TEMPLATE_FILENAME));

                if (template != null) {
                    RestoreFormData(template);
                }
            }

            testImage.Visibility = Visibility.Visible;
            form.Visibility = Visibility.Visible;
            statusBar.Text = "";
        });
    }

    /// <summary>
    /// Builds the settings from the form. Each property is read from the control of the same name: a bool from
    /// IsChecked, an array from the controls named after the property plus the index where such a control exists, and
    /// any other value from the text of a text box or combo box, converted to the property's type.
    /// </summary>
    /// <returns>The current settings of the form.</returns>
    public FormData ReadFormData() {
        FormData formData = new();

        foreach (PropertyInfo property in typeof(FormData).GetProperties(BindingFlags.Public | BindingFlags.Instance)) {
            if (property.PropertyType == typeof(bool)) {
                property.SetValue(formData, ((ToggleButton)Control(property.Name)!).IsChecked == true);
            } else if (property.PropertyType.IsArray) {
                int[] values = (int[])property.GetValue(formData)!;

                foreach (int index in Enumerable.Range(0, values.Length)
                    .Where(index => Control($"{property.Name}{index}") != null)) {
                    values[index] = int.Parse(ControlText(Control($"{property.Name}{index}")!));
                }
            } else {
                property.SetValue(formData,
                    Convert.ChangeType(ControlText(Control(property.Name)!), property.PropertyType));
            }
        }

        return formData;

        object? Control(string name) => GetType().GetField(name,
            BindingFlags.Instance | BindingFlags.NonPublic | BindingFlags.IgnoreCase)?.GetValue(this);

        static string ControlText(object control) =>
            control is TextBox textBox ? textBox.Text : ((ComboBox)control).Text;
    }

    /// <summary>
    /// Writes every property to the control of the same name on this page, then validates the form. A bool sets
    /// IsChecked (a radio button only when true), an array fills the controls named after the property plus the index,
    /// and other values set the text of a text box or combo box. A property without a control is skipped.
    /// </summary>
    /// <param name="formData">The settings to write to the form.</param>
    /// <exception cref="Exception">A matching control is neither a text box nor a combo box.</exception>
    public void RestoreFormData(FormData formData) {
        foreach (var fieldInfo in formData.GetType().GetProperties(BindingFlags.Public | BindingFlags.Instance)) {
            if (fieldInfo.PropertyType == typeof(bool)) {
                AssignIsChecked(GetType().GetField(fieldInfo.Name,
                        BindingFlags.Instance | BindingFlags.NonPublic | BindingFlags.IgnoreCase)
                    ?.GetValue(this), (bool)fieldInfo.GetValue(formData)!);
            } else if (fieldInfo.PropertyType.IsArray) {
                var array = (Array) fieldInfo.GetValue(formData)!;

                for (int i = 0; i < array.Length; ++i) {
                    AssignText(GetType().GetField($"{fieldInfo.Name}{i}",
                            BindingFlags.Instance | BindingFlags.NonPublic | BindingFlags.IgnoreCase)
                        ?.GetValue(this), array.GetValue(i));
                }
            } else {
                AssignText(GetType().GetField(fieldInfo.Name,
                        BindingFlags.Instance | BindingFlags.NonPublic | BindingFlags.IgnoreCase)
                    ?.GetValue(this), fieldInfo.GetValue(formData));
            }

            void AssignIsChecked(object? control, bool value) {
                if (control != null && (value || control is not RadioButton)) {
                    ((ToggleButton)control).IsChecked = value;
                }
            }

            void AssignText(object? control, object? value) {
                if (control != null) {
                    if (control is TextBox textBox) {
                        textBox.Text = $"{value}";
                    } else if (control is ComboBox comboBox) {
                        comboBox.Text = $"{value}";
                    } else {
                        throw new Exception("Unknown control type being restored from template.");
                    }
                }
            }
        }

        ValidateFormData();
    }

    /// <summary>Returns the window that holds this page.</summary>
    public AppWindow GetWindow() => (AppWindow)Parent;

    /// <summary>
    /// Reads a settings template from a JSON file over the current settings of the form, so a setting missing from
    /// the file keeps its form value.
    /// </summary>
    /// <param name="templatePath">Path of the template file.</param>
    /// <returns>The settings, or null when the file does not exist, is empty or holds only null.</returns>
    public static FormData? LoadTemplate(string templatePath) {
        if (File.Exists(templatePath)) {
            string template = File.ReadAllText(templatePath);

            if (template.Length == 0 || template == JsonConvert.Null) {
                return null;
            }

            FormData formData = Instance.ReadFormData();
            JsonConvert.PopulateObject(template, formData);
            return formData;
        }

        return null;
    }

    /// <summary>Writes the settings to a JSON file as a template.</summary>
    /// <param name="formData">The settings to write.</param>
    /// <param name="templatePath">Path of the template file.</param>
    /// <returns>Null on success, or the error message after the exception has been logged.</returns>
    public static string? SaveTemplate(FormData formData, string templatePath) {
        try {
            File.WriteAllText(templatePath, JsonConvert.SerializeObject(formData, Formatting.Indented,
                new JsonSerializerSettings { Converters = [new JsonWriterDecimal()] }));
        } catch (Exception e) {
            UAssetData.LogException(e);
            return e.Message;
        }

        return null;
    }

    /// <summary>
    /// Corrects every numeric box of the form: an empty or unreadable box gets its default value, and a value
    /// outside its range is set to the nearest bound. A combo box with an unknown text gets its default item.
    /// </summary>
    /// <param name="seed">Default value for an empty Random Seed box.</param>
    public void ValidateFormData(int seed = 0) {
        ValidateNumericText(predatorChance, 0, 30, 100);
        ValidateNumericText(randomSeed, 0, seed);
        ValidateNumericText(groupMin, 1);
        ValidateNumericText(groupMax, int.Parse(groupMin.Text));
        ValidateNumericText(groupMinBoss, 1);
        ValidateNumericText(groupMaxBoss, int.Parse(groupMinBoss.Text));

        ValidateNumericText(humanBossMin, 1, 3, 3);
        ValidateNumericText(humanBossMax, int.Parse(humanBossMin.Text), 3, 3);
        ValidateNumericText(humanBossBossMin, 1, null, int.Parse(humanBossMax.Text));
        ValidateNumericText(humanBossBossMax, int.Parse(humanBossBossMin.Text), null, int.Parse(humanBossMax.Text));
        ValidateNumericText(humanBossPalMin, 0, null, 3);
        ValidateNumericText(humanBossPalMax, int.Parse(humanBossPalMin.Text), null, 3);
        ValidateNumericText(humanBossPalBossMin, 0, null, int.Parse(humanBossPalMax.Text));
        ValidateNumericText(humanBossPalBossMax, int.Parse(humanBossPalBossMin.Text), null,
            int.Parse(humanBossPalMax.Text));

        ValidateNumericText(spawnListSize, 1, 50);
        ValidateNumericText(vanillaPlusChance, 1, 50, 99);
        ValidateNumericText(fieldLevel, 0, 100);
        ValidateNumericText(dungeonLevel, 0, 100);
        ValidateNumericText(fieldBossLevel, 0, 100);
        ValidateNumericText(dungeonBossLevel, 0, 100);
        ValidateNumericText(predatorLevel, 0, 100);
        ValidateNumericText(cageLevel, 0, 100);
        ValidateNumericText(levelCap, 1, 80);
        ValidateNumericText(bossAddLevel, 0, 85);
        ValidateNumericText(randomLevelMin, 1, 1, int.Parse(levelCap.Text));
        ValidateNumericText(randomLevelMax, Math.Max(1, int.Parse(randomLevelMin.Text)), int.Parse(levelCap.Text),
            int.Parse(levelCap.Text));
        ValidateNumericText(rarity67MinLevel, 1, Math.Min(18, int.Parse(levelCap.Text)), int.Parse(levelCap.Text));
        ValidateNumericText(rarity8UpMinLevel, 1, Math.Min(30, int.Parse(levelCap.Text)), int.Parse(levelCap.Text));
        ValidateNumericText(bossesEverywhereChance, 1, 5, 100);
        ValidateNumericText(bossesEverywhereDungeonsChance, 1, 5, 100);
        ValidateNumericText(bossEggsChance, 1, 5, 100);

        ValidateNumericText(humanDamageCap, 0m, 1);
        ValidateNumericText(humanBossDamageCap, 0m, 2);
        ValidateNumericText(predatorDamageCap, 0m, 2);
        ValidateNumericText(raidDamageCap, 0m, 9999);

        ValidateNumericText(weightUniformMin, 1, 10);
        ValidateNumericText(weightUniformMax, int.Parse(weightUniformMin.Text));
        ValidateNumericText(weightCustom1, 0, 60);
        ValidateNumericText(weightCustom2, 0, 60);
        ValidateNumericText(weightCustom3, 0, 60);
        ValidateNumericText(weightCustom4, 0, 25);
        ValidateNumericText(weightCustom5, 0, 25);
        ValidateNumericText(weightCustom6, 0, 10);
        ValidateNumericText(weightCustom7, 0, 10);
        ValidateNumericText(weightCustom8, 0, 5);
        ValidateNumericText(weightCustom9, 0, 1);
        ValidateNumericText(weightCustom10, 0, 1);
        ValidateNumericText(weightCustom20, 0, 1);
        ValidateNumericText(humanRarity, 1, 4, 20);
        ValidateNumericText(humanBossRarity, 1, 5, 20);
        ValidateNumericText(maxCageRarity, 1, 9, 20);
        ValidateNumericText(humanWeight, 0, 100);
        ValidateNumericText(humanWeightAggro, 0, 25);
        ValidateNumericText(weightNightOnly, 0m, 1000);
        ValidateNumericText(baseCountMin, 0, 1);
        ValidateNumericText(baseCountMax, Math.Max(1, int.Parse(baseCountMin.Text)));
        ValidateNumericText(fieldCount, 0, 100);
        ValidateNumericText(dungeonCount, 0, 100);
        ValidateNumericText(fieldBossCount, 0, 100);
        ValidateNumericText(dungeonBossCount, 0, 100);
        ValidateNumericText(predatorCount, 0, 100);
        ValidateNumericText(countClampMin, 0, 0);
        ValidateNumericText(countClampMax, Math.Max(1, int.Parse(countClampMin.Text)));
        ValidateNumericText(countClampFirstMin, 0, 0);
        ValidateNumericText(countClampFirstMax, Math.Max(1, int.Parse(countClampFirstMin.Text)));
        ValidateNumericText(countClampBossMin, 0, 0);
        ValidateNumericText(countClampBossMax, Math.Max(1, int.Parse(countClampBossMin.Text)));
        ValidateNumericText(countClampFirstBossMin, 0, 0);
        ValidateNumericText(countClampFirstBossMax, Math.Max(1, int.Parse(countClampFirstBossMin.Text)));
        ValidateNumericText(eggRespawnHours, 0, 3);
        ValidateNumericText(eggRespawnMinutes, 0, 0);
        ValidateNumericText(eggRespawnSeconds, 0, 0);

        if (!GroupWeightModes.Contains(weightCustomMode.Text)) {
            weightCustomMode.SelectedItem = GroupWeightMode.WeightMinimum;
        }

        if (!OverflowFixModes.Contains(overflowFixMode.Text)) {
            overflowFixMode.SelectedItem = OverflowFixMode.Dynamic;
        }

        if (!LevelScaleModes.Contains(levelScaleMode.Text)) {
            levelScaleMode.SelectedItem = LevelScaleMode.BothLevels;
        }

        static void ValidateNumericText<T>(TextBox textBox, T minValue, T? defaultValue = null, T? maxValue = null)
            where T : struct, INumber<T> {
            defaultValue ??= minValue;

            try {
                if (textBox.Text.Length == 0) {
                    textBox.Text = $"{defaultValue}";
                } else if (T.Parse(textBox.Text, null) < minValue) {
                    textBox.Text = $"{minValue}";
                } else if (maxValue != null && T.Parse(textBox.Text, null) > maxValue) {
                    textBox.Text = $"{maxValue}";
                }
            } catch // FormatException, OverflowException
              {
                textBox.Text = $"{defaultValue}";
            }
        }
    }

    /// <summary>Opens the mod's Nexus Mods page through explorer.exe.</summary>
    private void InfoButton_Click(object sender, RoutedEventArgs e)
        => Process.Start(new ProcessStartInfo("explorer.exe",
            ["https://www.nexusmods.com/palworld/mods/1706"]) { CreateNoWindow = true });

    /// <summary>True while a generation thread runs; <see cref="Randomize_Click"/> ignores clicks meanwhile.</summary>
    private bool generating = false;
    /// <summary>
    /// Backs up the spawn editor's area list, then starts a generation run on a new thread. Unless No Randomization is
    /// selected, it picks a new seed and writes it to the seed box when the seed is not locked. It validates the form
    /// and disables the Generate and save buttons. The thread hands the generated areas to the spawn editor. An
    /// exception in the thread is rethrown on the UI thread.
    /// </summary>
    private void Randomize_Click(object sender, RoutedEventArgs e) {
        if (generating) {
            return;
        }

        PalSpawnPage.Instance.SaveBackup();
        statusBar.Text = "⏱️ Generating...";
        generating = true;
        generateButton.IsEnabled = false;
        savePalSchema.IsEnabled = false;
        int seed = 0;

        if (methodNone.IsChecked != true) {
            seed = new Random().Next(1000000000);

            if (randomSeedLocked.IsChecked != true) {
                randomSeed.Text = $"{seed}";
            }
        }

        ValidateFormData(seed);
        FormData formData = ReadFormData();
        bool writeOutputLog = outputLog.IsChecked == true;
        new Thread(() => {
            try {
                List<AreaData> generatedAreas = Randomize.GeneratePalSpawns(formData, writeOutputLog);
                Dispatcher.Invoke(() => PalSpawnPage.Instance.areaList.ItemsSource = generatedAreas);
            } catch (Exception e) {
                Dispatcher.BeginInvoke(() => ExceptionDispatchInfo.Capture(e).Throw());
            }

            Dispatcher.Invoke(() => statusBar.Text = "✔️ Generation complete.");
            generating = false;
            Dispatcher.Invoke(() => {
                generateButton.IsEnabled = true;
                savePalSchema.IsEnabled = true;
            });
        }).Start();
    }

    /// <summary>
    /// Saves the generated spawns as a PalSchema mod through <see cref="PalSpawnPage.SavePalSchema"/>.
    /// </summary>
    private void SavePalSchema_Click(object sender, RoutedEventArgs e) => PalSpawnPage.Instance.SavePalSchema();

    /// <summary>Shows the spawn editor window and focuses it.</summary>
    private void ViewSpawns_Click(object sender, RoutedEventArgs e) {
        PalSpawnPage.Instance.GetWindow().ShowClean();
        PalSpawnPage.Instance.GetWindow().Focus();
    }

    /// <summary>
    /// Asks for a file name and saves the current settings there as a template. Shows an error box if saving fails.
    /// </summary>
    private void SaveTemplate_Click(object sender, RoutedEventArgs e) {
        SaveFileDialog saveDialog = new()
        {
            FileName = $"Pal-Spawn-Randomizer-Template-{DateTime.Now:MM-dd-yy-HH-mm-ss}",
            DefaultExt = ".json",
            Filter = "JavaScript Object Notation|*.json|All files|*.*"
        };

        if (saveDialog.ShowDialog() == true) {
            ValidateFormData();
            string? message = SaveTemplate(ReadFormData()/* { RandomSeedLocked = true }*/, saveDialog.FileName);

            if (message != null) {
                MessageBox.Show(GetWindow(), message, "Failed to Save Template", MessageBoxButton.OK,
                    MessageBoxImage.Error);
            }
        }
    }

    /// <summary>
    /// Asks for a template file and applies it to the form. Reports success or failure in a message box.
    /// </summary>
    private void LoadTemplate_Click(object sender, RoutedEventArgs e) {
        OpenFileDialog openDialog = new()
        {
            DefaultExt = ".json",
            Filter = "JavaScript Object Notation|*.json|All files|*.*"
        };

        if (openDialog.ShowDialog() == true && openDialog.FileName != string.Empty) {
            ValidateFormData();
            FormData? formData = LoadTemplate(openDialog.FileName);

            if (formData != null) {
                RestoreFormData(formData);
                ValidateFormData();
                MessageBox.Show(GetWindow(), "Successfully applied template.", "Template Applied", MessageBoxButton.OK,
                    MessageBoxImage.None);
            } else {
                MessageBox.Show(GetWindow(), "Failed to apply template!", "Apply Template Failed", MessageBoxButton.OK,
                    MessageBoxImage.Error);
            }
        }
    }

    /// <summary>Selects Custom Groups Count when its box gets focus.</summary>
    private void SpawnListSize_GotFocus(object sender, RoutedEventArgs e) => methodCustomSize.IsChecked = true;

    /// <summary>Selects Random Weight Range when one of its boxes gets focus.</summary>
    private void WeightTypeUniform_GotFocus(object sender, RoutedEventArgs e) => weightTypeUniform.IsChecked = true;

    /// <summary>Checks Minimum Level For Rare Pals when one of its boxes gets focus.</summary>
    private void RarityMinLevel_GotFocus(object sender, RoutedEventArgs e) => rarityLevelBoost.IsChecked = true;

    /// <summary>Closes the advanced rarity weight panel when Rarity-Based Weights is deselected.</summary>
    private void WeightTypeCustom_Unchecked(object sender, RoutedEventArgs e) => weightCustomAdvanced.IsChecked = false;

    /// <summary>Selects Rarity-Based Weights when Advanced is pressed.</summary>
    private void WeightCustomAdvanced_Checked(object sender, RoutedEventArgs e) => weightTypeCustom.IsChecked = true;

    /// <summary>Checks Add To Vanilla when its percentage box gets focus.</summary>
    private void VanillaPlusChance_GotFocus(object sender, RoutedEventArgs e) => vanillaPlus.IsChecked = true;

    /// <summary>Checks Bosses Everywhere when its percentage box gets focus.</summary>
    private void BossesEverywhereChance_GotFocus(object sender, RoutedEventArgs e) => bossesEverywhere.IsChecked = true;

    /// <summary>Checks Bosses Everywhere (Dungeons) when its percentage box gets focus.</summary>
    private void BossesEverywhereDungeonsChance_GotFocus(object sender, RoutedEventArgs e)
        => bossesEverywhereDungeons.IsChecked = true;

    /// <summary>Checks Boss Eggs when its percentage box gets focus.</summary>
    private void BossEggsChance_GotFocus(object sender, RoutedEventArgs e) => bossEggs.IsChecked = true;

    /// <summary>
    /// Rejects typed text unless the box text stays empty or a whole number from 1 to 99. See
    /// <see cref="SharedWindow.PositiveIntSize2_PreviewTextInput"/>.
    /// </summary>
    private void PositiveIntSize2_PreviewTextInput(object sender, TextCompositionEventArgs e)
        => SharedWindow.PositiveIntSize2_PreviewTextInput(sender, e);
    /// <summary>
    /// Cancels a paste unless the box text stays empty or a whole number from 1 to 99. See
    /// <see cref="SharedWindow.PositiveIntSize2_Pasting"/>.
    /// </summary>
    private void PositiveIntSize2_Pasting(object sender, DataObjectPastingEventArgs e)
        => SharedWindow.PositiveIntSize2_Pasting(sender, e);
    /// <summary>
    /// Rejects typed text unless the box text stays empty or a whole number from 1 to 100. See
    /// <see cref="SharedWindow.PositiveIntPercent_PreviewTextInput"/>.
    /// </summary>
    private void PositiveIntPercent_PreviewTextInput(object sender, TextCompositionEventArgs e)
        => SharedWindow.PositiveIntPercent_PreviewTextInput(sender, e);
    /// <summary>
    /// Cancels a paste unless the box text stays empty or a whole number from 1 to 100. See
    /// <see cref="SharedWindow.PositiveIntPercent_Pasting"/>.
    /// </summary>
    private void PositiveIntPercent_Pasting(object sender, DataObjectPastingEventArgs e)
        => SharedWindow.PositiveIntPercent_Pasting(sender, e);
    /// <summary>
    /// Rejects typed text unless the box text stays empty or a whole number from 1 to 999. See
    /// <see cref="SharedWindow.PositiveIntSize3_PreviewTextInput"/>.
    /// </summary>
    private void PositiveIntSize3_PreviewTextInput(object sender, TextCompositionEventArgs e)
        => SharedWindow.PositiveIntSize3_PreviewTextInput(sender, e);
    /// <summary>
    /// Cancels a paste unless the box text stays empty or a whole number from 1 to 999. See
    /// <see cref="SharedWindow.PositiveIntSize3_Pasting"/>.
    /// </summary>
    private void PositiveIntSize3_Pasting(object sender, DataObjectPastingEventArgs e)
        => SharedWindow.PositiveIntSize3_Pasting(sender, e);
    /// <summary>
    /// Rejects typed text unless the box text stays empty or a whole number from 1 to 9999. See
    /// <see cref="SharedWindow.PositiveIntSize4_PreviewTextInput"/>.
    /// </summary>
    private void PositiveIntSize4_PreviewTextInput(object sender, TextCompositionEventArgs e)
        => SharedWindow.PositiveIntSize4_PreviewTextInput(sender, e);
    /// <summary>
    /// Cancels a paste unless the box text stays empty or a whole number from 1 to 9999. See
    /// <see cref="SharedWindow.PositiveIntSize4_Pasting"/>.
    /// </summary>
    private void PositiveIntSize4_Pasting(object sender, DataObjectPastingEventArgs e)
        => SharedWindow.PositiveIntSize4_Pasting(sender, e);
    /// <summary>
    /// Rejects typed text unless the box text stays empty or a whole number from 0 to 99. See
    /// <see cref="SharedWindow.NonNegIntSize2_PreviewTextInput"/>.
    /// </summary>
    private void NonNegIntSize2_PreviewTextInput(object sender, TextCompositionEventArgs e)
        => SharedWindow.NonNegIntSize2_PreviewTextInput(sender, e);
    /// <summary>
    /// Cancels a paste unless the box text stays empty or a whole number from 0 to 99. See
    /// <see cref="SharedWindow.NonNegIntSize2_Pasting"/>.
    /// </summary>
    private void NonNegIntSize2_Pasting(object sender, DataObjectPastingEventArgs e)
        => SharedWindow.NonNegIntSize2_Pasting(sender, e);
    /// <summary>
    /// Rejects typed text unless the box text stays empty or a whole number from 0 to 100. See
    /// <see cref="SharedWindow.NonNegIntPercent_PreviewTextInput"/>.
    /// </summary>
    private void NonNegIntPercent_PreviewTextInput(object sender, TextCompositionEventArgs e)
        => SharedWindow.NonNegIntPercent_PreviewTextInput(sender, e);
    /// <summary>
    /// Cancels a paste unless the box text stays empty or a whole number from 0 to 100. See
    /// <see cref="SharedWindow.NonNegIntPercent_Pasting"/>.
    /// </summary>
    private void NonNegIntPercent_Pasting(object sender, DataObjectPastingEventArgs e)
        => SharedWindow.NonNegIntPercent_Pasting(sender, e);
    /// <summary>
    /// Rejects typed text unless the box text stays empty or a whole number from 0 to 999. See
    /// <see cref="SharedWindow.NonNegIntSize3_PreviewTextInput"/>.
    /// </summary>
    private void NonNegIntSize3_PreviewTextInput(object sender, TextCompositionEventArgs e)
        => SharedWindow.NonNegIntSize3_PreviewTextInput(sender, e);
    /// <summary>
    /// Cancels a paste unless the box text stays empty or a whole number from 0 to 999. See
    /// <see cref="SharedWindow.NonNegIntSize3_Pasting"/>.
    /// </summary>
    private void NonNegIntSize3_Pasting(object sender, DataObjectPastingEventArgs e)
        => SharedWindow.NonNegIntSize3_Pasting(sender, e);
    /// <summary>
    /// Rejects typed text unless the box text stays empty or a whole number from 0 to 9999. See
    /// <see cref="SharedWindow.NonNegIntSize4_PreviewTextInput"/>.
    /// </summary>
    private void NonNegIntSize4_PreviewTextInput(object sender, TextCompositionEventArgs e)
        => SharedWindow.NonNegIntSize4_PreviewTextInput(sender, e);
    /// <summary>
    /// Cancels a paste unless the box text stays empty or a whole number from 0 to 9999. See
    /// <see cref="SharedWindow.NonNegIntSize4_Pasting"/>.
    /// </summary>
    private void NonNegIntSize4_Pasting(object sender, DataObjectPastingEventArgs e)
        => SharedWindow.NonNegIntSize4_Pasting(sender, e);
    /// <summary>
    /// Rejects typed text unless the box text stays empty or a whole number from 0 to 99999. See
    /// <see cref="SharedWindow.NonNegIntSize5_PreviewTextInput"/>.
    /// </summary>
    private void NonNegIntSize5_PreviewTextInput(object sender, TextCompositionEventArgs e)
        => SharedWindow.NonNegIntSize5_PreviewTextInput(sender, e);
    /// <summary>
    /// Cancels a paste unless the box text stays empty or a whole number from 0 to 99999. See
    /// <see cref="SharedWindow.NonNegIntSize5_Pasting"/>.
    /// </summary>
    private void NonNegIntSize5_Pasting(object sender, DataObjectPastingEventArgs e)
        => SharedWindow.NonNegIntSize5_Pasting(sender, e);
    /// <summary>
    /// Rejects typed text unless the box text stays empty or a whole number from 0 to 999999999. See
    /// <see cref="SharedWindow.NonNegIntSize9_PreviewTextInput"/>.
    /// </summary>
    private void NonNegIntSize9_PreviewTextInput(object sender, TextCompositionEventArgs e)
        => SharedWindow.NonNegIntSize9_PreviewTextInput(sender, e);
    /// <summary>
    /// Cancels a paste unless the box text stays empty or a whole number from 0 to 999999999. See
    /// <see cref="SharedWindow.NonNegIntSize9_Pasting"/>.
    /// </summary>
    private void NonNegIntSize9_Pasting(object sender, DataObjectPastingEventArgs e)
        => SharedWindow.NonNegIntSize9_Pasting(sender, e);
    /// <summary>
    /// Rejects typed text unless the box text stays empty or a non-negative number of up to 5 digits and at most 6
    /// characters (5 if it ends in the point). See <see cref="SharedWindow.NonNegDecSize5_PreviewTextInput"/>.
    /// </summary>
    private void NonNegDecSize5_PreviewTextInput(object sender, TextCompositionEventArgs e)
        => SharedWindow.NonNegDecSize5_PreviewTextInput(sender, e);
    /// <summary>
    /// Cancels a paste unless the box text stays empty or a non-negative number of up to 5 digits and at most 6
    /// characters (5 if it ends in the point). See <see cref="SharedWindow.NonNegDecSize5_Pasting"/>.
    /// </summary>
    private void NonNegDecSize5_Pasting(object sender, DataObjectPastingEventArgs e)
        => SharedWindow.NonNegDecSize5_Pasting(sender, e);
}