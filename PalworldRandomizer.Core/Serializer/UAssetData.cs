using System.IO;

namespace PalworldRandomizer.Core.Serializer;

/// <summary>
/// Builds the paths of the files kept in the app data folder and the names of the icons below its images folder, and
/// writes the error log there.
/// </summary>
public static class UAssetData {
    /// <summary>
    /// The app data folder, Palworld-Randomizer inside the local application data folder, with no trailing
    /// separator. Set when the class loads, so it is never null.
    /// </summary>
    private static readonly string _appDataPath = Path.Combine(
        Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "Palworld-Randomizer");

    /// <summary>
    /// The name of the error log file in the app data folder.
    /// </summary>
    private const string _errorLogFile = "error-log.txt";

    /// <summary>
    /// Appends the current time and <paramref name="exception"/> to error-log.txt in the app data folder. A file error
    /// while writing goes to standard error.
    /// </summary>
    public static void LogException(Exception exception) =>
        AppendToErrorLog(ErrorLogEntry(DateTime.Now.ToString(), exception));

    /// <summary>
    /// Appends <paramref name="entry"/>, one finished entry, to error-log.txt in the app data folder, which it creates
    /// when it is missing. A file error while writing goes to standard error.
    /// </summary>
    private static void AppendToErrorLog(string entry) {
        try {
            Directory.CreateDirectory(AppDataPath());
            File.AppendAllText(AppDataPath(_errorLogFile), entry);
        } catch (IOException writeFailure) {
            Console.Error.WriteLine(writeFailure.Message);
        } catch (UnauthorizedAccessException writeFailure) {
            Console.Error.WriteLine(writeFailure.Message);
        }
    }

    /// <summary>
    /// The text of one error log entry: <paramref name="time"/>, then <paramref name="exception"/>, then empty lines.
    /// </summary>
    private static string ErrorLogEntry(string time, Exception exception) => $"{time}\n{exception}\n\n\n";

    /// <summary>
    /// Returns <paramref name="path"/> appended to the app data folder, or the folder itself when no path is given.
    /// </summary>
    public static string AppDataPath(string path = "") => Path.Combine(_appDataPath, path);
    /// <summary>
    /// Returns <paramref name="path"/> inside the Assets folder of the app data folder, or the folder itself when no
    /// path is given.
    /// </summary>
    public static string AssetsPath(string path = "") => AppDataPath(Path.Combine("Assets", path));
    /// <summary>
    /// Returns the same path as <see cref="AssetsPath"/>: the spawner files sit directly in the Assets folder.
    /// </summary>
    public static string PalSpawnerPath(string path = "") => AssetsPath(path);
    /// <summary>
    /// Returns <paramref name="path"/> inside the Assets\PalEgg folder, or the folder itself when no path is given.
    /// </summary>
    public static string PalEggPath(string path = "") => AssetsPath(Path.Combine("PalEgg", path));
    /// <summary>
    /// Returns <paramref name="path"/> inside the Data folder of the app data folder, or the folder itself when no
    /// path is given.
    /// </summary>
    public static string DataPath(string path = "") => AppDataPath(Path.Combine("Data", path));
    /// <summary>
    /// Returns <paramref name="path"/> inside the Images folder of the app data folder, or the folder itself when no
    /// path is given.
    /// </summary>
    public static string ImagesPath(string path = "") => AppDataPath(Path.Combine("Images", path));
    /// <summary>
    /// Returns the icon name of <paramref name="path"/> in the PalIcon folder below the images folder, or the name of
    /// that folder when no path is given.
    /// </summary>
    public static string PalIconPath(string path = "") => Path.Combine("PalIcon", path);
    /// <summary>
    /// Returns the icon name of <paramref name="path"/> in the Symbol folder below the images folder, where the
    /// pictures of the element types and the kinds of work suitability and the symbols for an alpha and for the night
    /// go, or the name of that folder when no path is given.
    /// </summary>
    public static string SymbolPath(string path = "") => Path.Combine("Symbol", path);
    /// <summary>
    /// Returns the icon name of <paramref name="path"/> in the NPC folder below the images folder, or the name of that
    /// folder when no path is given.
    /// </summary>
    public static string NpcIconPath(string path = "") => Path.Combine("NPC", path);
    /// <summary>
    /// Returns the icon name of <paramref name="path"/> in the InventoryItemIcon folder below the images folder, where
    /// the weapon icons go, or the name of that folder when no path is given.
    /// </summary>
    public static string WeaponIconPath(string path = "") => Path.Combine("InventoryItemIcon", path);
    /// <summary>
    /// Returns <paramref name="path"/> inside the Imports folder of the app data folder, or the folder itself when no
    /// path is given.
    /// </summary>
    public static string ImportsPath(string path = "") => AppDataPath(Path.Combine("Imports", path));
}