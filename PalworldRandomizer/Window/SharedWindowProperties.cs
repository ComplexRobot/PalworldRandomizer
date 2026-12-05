using System.Data;
using System.Globalization;
using System.IO;
using System.Runtime.InteropServices;
using System.Text.RegularExpressions;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Data;
using System.Windows.Input;
using System.Windows.Interop;
using Newtonsoft.Json;
using PalworldRandomizer.Serializer;

namespace PalworldRandomizer.Window;

/// <summary>
/// Settings stored in the global config file, <c>Config\GlobalConfig.json</c> in the app data folder.
/// </summary>
public class ConfigData {
    /// <summary>
    /// Palworld installation folder; the game archive is read from <c>Pal\Content\Paks\Pal-Windows.pak</c> inside it.
    /// Defaults to the Steam install path.
    /// </summary>
    public string InstallationDirectory { get; set; } = @"C:\Program Files (x86)\Steam\steamapps\common\Palworld";
    /// <summary>
    /// Game version read from the game files at the last startup. A different version at the next startup marks the
    /// game as updated.
    /// </summary>
    public string GameVersion { get; set; } = "0.0.0.0";
    /// <summary>
    /// The app's asset version, stored at every startup. When the stored value is lower than the app's asset version
    /// and <see cref="AutoReplaceOldFiles"/> is set, the files are rewritten at startup.
    /// </summary>
    public float AssetVersion { get; set; } = 0;
    /// <summary>
    /// Whether the bundled asset files are rewritten at startup when <see cref="AssetVersion"/> is older than the app's
    /// asset version.
    /// </summary>
    public bool AutoReplaceOldFiles { get; set; } = true;
    /// <summary>
    /// Whether the main form is saved as a template on exit and restored from it at the next startup.
    /// </summary>
    public bool AutoRestoreTemplate { get; set; } = true;
    /// <summary>
    /// Whether the main window's output log option is checked; saved on exit and restored at startup.
    /// </summary>
    public bool OutputLog { get; set; } = false;
    /// <summary>
    /// Copied to <see cref="Randomizer.Randomize.AutoSaveRestoreBackups"/> once the main page has waited for the game
    /// data load. That value decides whether spawn list backups are written to the <c>Backups</c> folder as CSV and
    /// whether <see cref="Randomizer.Randomize.RestoreBackup"/> loads the newest backup or log CSV. The game data load
    /// calls <see cref="Randomizer.Randomize.RestoreBackup"/>, so the startup restore can run before the copy.
    /// </summary>
    public bool AutoSaveRestoreBackups { get; set; } = true;
    /// <summary>
    /// Whether each generated spawn list is written to the <c>Log</c> folder as CSV, together with the form settings as
    /// JSON.
    /// </summary>
    public bool AutoSaveGenerationData { get; set; } = true;
}

/// <summary>
/// Helpers shared by the app's windows: the global config file, the dark title bar and input validation for numeric
/// text boxes.
/// </summary>
internal static partial class SharedWindow {
    /// <summary>Path of the global config file, relative to the app data folder.</summary>
    public const string GLOBAL_GONFIG_FILENAME = @"Config\GlobalConfig.json";

    /// <summary>
    /// Reads the global config file. Returns default settings when the file is missing or deserializes to null.
    /// </summary>
    public static ConfigData GetConfig() {
        string configFilePath = UAssetData.AppDataPath(GLOBAL_GONFIG_FILENAME);

        if (File.Exists(configFilePath)) {
            ConfigData? config = JsonConvert.DeserializeObject<ConfigData>(File.ReadAllText(configFilePath));

            if (config != null) {
                return config;
            }
        }

        return new();
    }

    /// <summary>
    /// Writes <paramref name="config"/> to the global config file as indented JSON, creating the <c>Config</c> folder
    /// if needed. An error is logged, not thrown.
    /// </summary>
    public static void SaveConfig(ConfigData config) {
        try {
            Directory.CreateDirectory(UAssetData.AppDataPath("Config"));
            File.WriteAllText(UAssetData.AppDataPath(GLOBAL_GONFIG_FILENAME),
                JsonConvert.SerializeObject(config, Formatting.Indented));
        } catch (Exception exception) {
            App.LogException(exception);
        }
    }

    /// <summary>
    /// Native <c>DwmSetWindowAttribute</c> from dwmapi.dll: sets a Desktop Window Manager attribute of a window.
    /// Returns 0 on success.
    /// </summary>
    [LibraryImport("dwmapi.dll")]
    private static partial int DwmSetWindowAttribute(IntPtr hwnd, int attr, [In] int[] attrValue, int attrSize);
    /// <summary>Native <c>SetWindowPos</c> from user32.dll. Nothing in the project calls it.</summary>
    [LibraryImport("user32.dll")]
    private static partial int SetWindowPos(IntPtr hWnd, IntPtr hWndInsertAfter, int X, int Y, int cx, int cy,
        uint uFlags);

    /// <summary>
    /// Turns on the dark title bar of <paramref name="window"/>: sets window attribute 19 to 1, and attribute 20 to 1
    /// if that call returns an error.
    /// </summary>
    public static void EnableDarkMode(System.Windows.Window window) {
        IntPtr windowHandle = new WindowInteropHelper(window).Handle;

        if (DwmSetWindowAttribute(windowHandle, 19, [1], 4) != 0) {
            DwmSetWindowAttribute(windowHandle, 20, [1], 4);
        }
    }

    /// <summary>
    /// Validates typed text against <paramref name="regex"/>. Marks the event handled, which blocks the input, when the
    /// text box text with the input in place of the selection would not match. A carriage return also clears keyboard
    /// focus and pushes the text to its binding source first.
    /// </summary>
    public static void TextBox_PreviewTextInput(Regex regex, object sender, TextCompositionEventArgs e) {
        var textBox = (TextBox) sender;

        if (e.Text == "\r") {
            Keyboard.ClearFocus();
            textBox.GetBindingExpression(TextBox.TextProperty)?.UpdateSource();
        }

        e.Handled = !regex.IsMatch(textBox.Text[..textBox.SelectionStart] + e.Text
            + textBox.Text[(textBox.SelectionStart + textBox.SelectionLength)..]);
    }

    /// <summary>
    /// Cancels a paste that is not text, or whose text in place of the selection would leave the text box not matching
    /// <paramref name="regex"/>.
    /// </summary>
    public static void TextBox_Pasting(Regex regex, object sender, DataObjectPastingEventArgs e) {
        if (!e.DataObject.GetDataPresent(typeof(string))) {
            e.CancelCommand();
            return;
        }

        string paste = (string) e.DataObject.GetData(typeof(string));
        var textBox = (TextBox) sender;

        if (!regex.IsMatch(textBox.Text[..textBox.SelectionStart] + paste
            + textBox.Text[(textBox.SelectionStart + textBox.SelectionLength)..])) {
            e.CancelCommand();
        }
    }

    /// <summary>
    /// Input manager hook run before each input event. A Space key press in the focused text box is also raised on it
    /// as a PreviewTextInput event with the text " ", so the text box's validation handlers can accept or reject the
    /// space; the key press is marked handled when that event is.
    /// </summary>
    public static void PreNotifyInput(object sender, NotifyInputEventArgs e) {
        if (e.StagingItem.Input is KeyEventArgs keyEventArgs && keyEventArgs.Key == Key.Space
            && keyEventArgs.RoutedEvent.Name == "KeyDown"
            && Keyboard.FocusedElement is TextBox textBox) {
            TextCompositionEventArgs eventArgs = new(keyEventArgs.Device, new(e.InputManager, textBox, " "))
            {
                RoutedEvent = TextCompositionManager.PreviewTextInputEvent
            };
            textBox.RaiseEvent(eventArgs);
            keyEventArgs.Handled = eventArgs.Handled;
        }
    }

    /// <summary>
    /// Input manager hook run after each input event. After any key press in the focused text box, raises
    /// PreviewTextInput with empty text on it and clears the text box when a handler marks that event handled, that is,
    /// when the text with the current selection removed fails the box's validation.
    /// </summary>
    public static void PostNotifyInput(object sender, NotifyInputEventArgs e) {
        if (e.StagingItem.Input is KeyEventArgs keyEventArgs && keyEventArgs.RoutedEvent.Name == "KeyDown"
            && Keyboard.FocusedElement is TextBox textBox) {
            TextCompositionEventArgs eventArgs = new(keyEventArgs.Device, new(e.InputManager, textBox, ""))
            {
                RoutedEvent = TextCompositionManager.PreviewTextInputEvent
            };
            textBox.RaiseEvent(eventArgs);

            if (eventArgs.Handled) {
                textBox.Text = "";
            }
        }
    }

    /// <summary>Matches text that is empty or a whole number from 1 to 99, written without leading zeros.</summary>
    [GeneratedRegex("^(?!0)[0-9]{0,2}$")]
    private static partial Regex positiveIntSize2Regex();
    /// <summary>
    /// Blocks typed input that would leave the text box anything other than empty or a whole number from 1 to 99.
    /// </summary>
    public static void PositiveIntSize2_PreviewTextInput(object sender, TextCompositionEventArgs e)
        => TextBox_PreviewTextInput(positiveIntSize2Regex(), sender, e);
    /// <summary>
    /// Cancels a paste that would leave the text box anything other than empty or a whole number from 1 to 99.
    /// </summary>
    public static void PositiveIntSize2_Pasting(object sender, DataObjectPastingEventArgs e)
        => TextBox_Pasting(positiveIntSize2Regex(), sender, e);

    /// <summary>Matches text that is empty or a whole number from 1 to 100, written without leading zeros.</summary>
    [GeneratedRegex("^(?:(?!0)[0-9]{0,2}|100)$")]
    private static partial Regex positiveIntPercentRegex();
    /// <summary>
    /// Blocks typed input that would leave the text box anything other than empty or a whole number from 1 to 100.
    /// </summary>
    public static void PositiveIntPercent_PreviewTextInput(object sender, TextCompositionEventArgs e)
        => TextBox_PreviewTextInput(positiveIntPercentRegex(), sender, e);
    /// <summary>
    /// Cancels a paste that would leave the text box anything other than empty or a whole number from 1 to 100.
    /// </summary>
    public static void PositiveIntPercent_Pasting(object sender, DataObjectPastingEventArgs e)
        => TextBox_Pasting(positiveIntPercentRegex(), sender, e);

    /// <summary>Matches text that is empty or a whole number from 1 to 999, written without leading zeros.</summary>
    [GeneratedRegex("^(?!0)[0-9]{0,3}$")]
    private static partial Regex positiveIntSize3Regex();
    /// <summary>
    /// Blocks typed input that would leave the text box anything other than empty or a whole number from 1 to 999.
    /// </summary>
    public static void PositiveIntSize3_PreviewTextInput(object sender, TextCompositionEventArgs e)
        => TextBox_PreviewTextInput(positiveIntSize3Regex(), sender, e);
    /// <summary>
    /// Cancels a paste that would leave the text box anything other than empty or a whole number from 1 to 999.
    /// </summary>
    public static void PositiveIntSize3_Pasting(object sender, DataObjectPastingEventArgs e)
        => TextBox_Pasting(positiveIntSize3Regex(), sender, e);

    /// <summary>Matches text that is empty or a whole number from 1 to 9999, written without leading zeros.</summary>
    [GeneratedRegex("^(?!0)[0-9]{0,4}$")]
    private static partial Regex positiveIntSize4Regex();
    /// <summary>
    /// Blocks typed input that would leave the text box anything other than empty or a whole number from 1 to 9999.
    /// </summary>
    public static void PositiveIntSize4_PreviewTextInput(object sender, TextCompositionEventArgs e)
        => TextBox_PreviewTextInput(positiveIntSize4Regex(), sender, e);
    /// <summary>
    /// Cancels a paste that would leave the text box anything other than empty or a whole number from 1 to 9999.
    /// </summary>
    public static void PositiveIntSize4_Pasting(object sender, DataObjectPastingEventArgs e)
        => TextBox_Pasting(positiveIntSize4Regex(), sender, e);

    /// <summary>
    /// Matches text that is empty or a whole number from 1 to 999999999, written without leading zeros.
    /// </summary>
    [GeneratedRegex("^(?!0)[0-9]{0,9}$")]
    private static partial Regex positiveIntSize9Regex();
    /// <summary>
    /// Blocks typed input that would leave the text box anything other than empty or a whole number from 1 to
    /// 999999999.
    /// </summary>
    public static void PositiveIntSize9_PreviewTextInput(object sender, TextCompositionEventArgs e)
        => TextBox_PreviewTextInput(positiveIntSize9Regex(), sender, e);
    /// <summary>
    /// Cancels a paste that would leave the text box anything other than empty or a whole number from 1 to 999. It
    /// checks <see cref="positiveIntSize3Regex"/>, not the 9-digit pattern that
    /// <see cref="PositiveIntSize9_PreviewTextInput"/> uses.
    /// </summary>
    public static void PositiveIntSize9_Pasting(object sender, DataObjectPastingEventArgs e)
        => TextBox_Pasting(positiveIntSize3Regex(), sender, e);

    /// <summary>Matches text that is empty or a whole number from 0 to 99, written without leading zeros.</summary>
    [GeneratedRegex("^(?:0|(?!0)[0-9]{0,2})$")]
    private static partial Regex nonNegIntSize2Regex();
    /// <summary>
    /// Blocks typed input that would leave the text box anything other than empty or a whole number from 0 to 99.
    /// </summary>
    public static void NonNegIntSize2_PreviewTextInput(object sender, TextCompositionEventArgs e)
        => TextBox_PreviewTextInput(nonNegIntSize2Regex(), sender, e);
    /// <summary>
    /// Cancels a paste that would leave the text box anything other than empty or a whole number from 0 to 99.
    /// </summary>
    public static void NonNegIntSize2_Pasting(object sender, DataObjectPastingEventArgs e)
        => TextBox_Pasting(nonNegIntSize2Regex(), sender, e);

    /// <summary>Matches text that is empty or a whole number from 0 to 100, written without leading zeros.</summary>
    [GeneratedRegex("^(?:0|(?!0)[0-9]{0,2}|100)$")]
    private static partial Regex nonNegIntPercentRegex();
    /// <summary>
    /// Blocks typed input that would leave the text box anything other than empty or a whole number from 0 to 100.
    /// </summary>
    public static void NonNegIntPercent_PreviewTextInput(object sender, TextCompositionEventArgs e)
        => TextBox_PreviewTextInput(nonNegIntPercentRegex(), sender, e);
    /// <summary>
    /// Cancels a paste that would leave the text box anything other than empty or a whole number from 0 to 100.
    /// </summary>
    public static void NonNegIntPercent_Pasting(object sender, DataObjectPastingEventArgs e)
        => TextBox_Pasting(nonNegIntPercentRegex(), sender, e);

    /// <summary>Matches text that is empty or a whole number from 0 to 999, written without leading zeros.</summary>
    [GeneratedRegex("^(?:0|(?!0)[0-9]{0,3})$")]
    private static partial Regex nonNegIntSize3Regex();
    /// <summary>
    /// Blocks typed input that would leave the text box anything other than empty or a whole number from 0 to 999.
    /// </summary>
    public static void NonNegIntSize3_PreviewTextInput(object sender, TextCompositionEventArgs e)
        => TextBox_PreviewTextInput(nonNegIntSize3Regex(), sender, e);
    /// <summary>
    /// Cancels a paste that would leave the text box anything other than empty or a whole number from 0 to 999.
    /// </summary>
    public static void NonNegIntSize3_Pasting(object sender, DataObjectPastingEventArgs e)
        => TextBox_Pasting(nonNegIntSize3Regex(), sender, e);

    /// <summary>Matches text that is empty or a whole number from 0 to 9999, written without leading zeros.</summary>
    [GeneratedRegex("^(?:0|(?!0)[0-9]{0,4})$")]
    private static partial Regex nonNegIntSize4Regex();
    /// <summary>
    /// Blocks typed input that would leave the text box anything other than empty or a whole number from 0 to 9999.
    /// </summary>
    public static void NonNegIntSize4_PreviewTextInput(object sender, TextCompositionEventArgs e)
        => TextBox_PreviewTextInput(nonNegIntSize4Regex(), sender, e);
    /// <summary>
    /// Cancels a paste that would leave the text box anything other than empty or a whole number from 0 to 9999.
    /// </summary>
    public static void NonNegIntSize4_Pasting(object sender, DataObjectPastingEventArgs e)
        => TextBox_Pasting(nonNegIntSize4Regex(), sender, e);

    /// <summary>Matches text that is empty or a whole number from 0 to 99999, written without leading zeros.</summary>
    [GeneratedRegex("^(?:0|(?!0)[0-9]{0,5})$")]
    private static partial Regex nonNegIntSize5Regex();
    /// <summary>
    /// Blocks typed input that would leave the text box anything other than empty or a whole number from 0 to 99999.
    /// </summary>
    public static void NonNegIntSize5_PreviewTextInput(object sender, TextCompositionEventArgs e)
        => TextBox_PreviewTextInput(nonNegIntSize5Regex(), sender, e);
    /// <summary>
    /// Cancels a paste that would leave the text box anything other than empty or a whole number from 0 to 99999.
    /// </summary>
    public static void NonNegIntSize5_Pasting(object sender, DataObjectPastingEventArgs e)
        => TextBox_Pasting(nonNegIntSize5Regex(), sender, e);

    /// <summary>
    /// Matches text that is empty or a whole number from 0 to 999999999, written without leading zeros.
    /// </summary>
    [GeneratedRegex("^(?:0|(?!0)[0-9]{0,9})$")]
    private static partial Regex nonNegIntSize9Regex();
    /// <summary>
    /// Blocks typed input that would leave the text box anything other than empty or a whole number from 0 to
    /// 999999999.
    /// </summary>
    public static void NonNegIntSize9_PreviewTextInput(object sender, TextCompositionEventArgs e)
        => TextBox_PreviewTextInput(nonNegIntSize9Regex(), sender, e);
    /// <summary>
    /// Cancels a paste that would leave the text box anything other than empty or a whole number from 0 to 999999999.
    /// </summary>
    public static void NonNegIntSize9_Pasting(object sender, DataObjectPastingEventArgs e)
        => TextBox_Pasting(nonNegIntSize9Regex(), sender, e);

    /// <summary>
    /// Matches text that is empty, 0, a whole number of up to 5 digits without leading zeros, or a number with one
    /// decimal point that starts with <c>0.</c> or a nonzero digit and is at most 6 characters long (5 if it ends in
    /// the point).
    /// </summary>
    [GeneratedRegex(@"^(0|(?!0)\d{0,5}|(?=.{0,5}[^.]?$)(0\.\d*|(?![0.])\d*\.\d*))$", RegexOptions.ExplicitCapture)]
    private static partial Regex NonNegDecSize5Regex();
    /// <summary>
    /// Blocks typed input that would leave the text box not matching <see cref="NonNegDecSize5Regex"/>.
    /// </summary>
    public static void NonNegDecSize5_PreviewTextInput(object sender, TextCompositionEventArgs e)
        => TextBox_PreviewTextInput(NonNegDecSize5Regex(), sender, e);
    /// <summary>Cancels a paste that would leave the text box not matching <see cref="NonNegDecSize5Regex"/>.</summary>
    public static void NonNegDecSize5_Pasting(object sender, DataObjectPastingEventArgs e)
        => TextBox_Pasting(NonNegDecSize5Regex(), sender, e);
}

/// <summary>
/// Binding converter that evaluates an arithmetic expression given as the converter parameter. Each <c>[i]</c> or
/// <c>{i}</c> in it is replaced by the i-th bound value: a number by its value, null or
/// <see cref="DependencyProperty.UnsetValue"/> by 0 and anything else by 1. The result comes from
/// <see cref="DataTable.Compute(string, string)"/>. Converting back throws <see cref="NotImplementedException"/>.
/// </summary>
public class MathConverter : IMultiValueConverter, IValueConverter {
    /// <inheritdoc/>
    public object Convert(object[] values, Type targetType, object parameter, CultureInfo culture) {
        static bool IsNumber(object value) => value is sbyte or byte or short or ushort or int or uint or long or ulong
            or float or double or decimal;
        string stringToParse = (string) parameter;

        for (int i = 0; i < values.Length; ++i) {
            string stringValue;

            if (IsNumber(values[i])) {
                stringValue = $"{values[i]}";
            } else if (values[i] == null || values[i] == DependencyProperty.UnsetValue) {
                stringValue = "0";
            } else {
                stringValue = "1";
            }

            stringToParse = new Regex($"(?:\\[{i}\\]|\\{{{i}\\}})").Replace(stringToParse, stringValue);
        }

        return new DataTable().Compute(stringToParse, null);
    }
    /// <inheritdoc/>
    public object Convert(object value, Type targetType, object parameter, CultureInfo culture)
        => Convert([value], targetType, parameter, culture);
    /// <inheritdoc/>
    public object[] ConvertBack(object value, Type[] targetTypes, object parameter, CultureInfo culture)
        => throw new NotImplementedException();
    /// <inheritdoc/>
    public object ConvertBack(object value, Type targetType, object parameter, CultureInfo culture)
        => throw new NotImplementedException();
}