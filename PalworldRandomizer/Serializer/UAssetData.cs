using System.IO;
using System.Resources;
using System.Text;
using System.Text.RegularExpressions;
using System.Xml;
using CUE4Parse.Compression;
using CUE4Parse.MappingsProvider.Usmap;
using IniParser.Model;
using IniParser.Parser;

namespace PalworldRandomizer.Serializer;

/// <summary>
/// Finds the Palworld installation, extracts the app's bundled resources and game assets into the app data folder,
/// and builds the paths of the files kept there.
/// </summary>
public static partial class UAssetData {
    /// <summary>
    /// Version of the extracted resource files. <see cref="Initialize"/> overwrites them when it is given a lower saved
    /// asset version and automatic replacement of old files is on.
    /// </summary>
    public const float ASSET_VERSION = 11;
    /// <summary>
    /// Returns the path of Pal-Windows.pak inside <paramref name="installationDirectory"/>.
    /// </summary>
    /// <param name="installationDirectory">The Palworld installation folder.</param>
    public static string ArchivePath(string installationDirectory) =>
        Path.Combine(installationDirectory, "Pal", "Content", "Paks", "Pal-Windows.pak");
    /// <summary>
    /// The app data folder, Palworld-Randomizer inside the local application data folder, with no trailing
    /// separator. Set when the class loads, so it is never null.
    /// </summary>
    private static readonly string appDataPath = Path.Combine(
        Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "Palworld-Randomizer");

    /// <summary>
    /// Matches the archive paths of the weapon icon textures that <see cref="Initialize"/> saves as PNG files.
    /// </summary>
    [GeneratedRegex(
        @"^Pal/Content/Others/InventoryItemIcon/Texture/T_itemicon_Weapon_"
            + @"(AssaultRifle_Default1|HandGun_Default|PumpActionShotgun|Launcher_Default|Bat|FragGrenade"
            + @"|FlameThrower_Default|GatlingGun|BowGun|LaserRifle"
            + @"|GuidedMissileLauncher|GrenadeLauncher|Katana)\.uasset$",
        RegexOptions.ExplicitCapture)]
    private static partial Regex WeaponIconRegex();

    /// <summary>
    /// Matches the text "skyisland". Only the commented-out asset search in <see cref="SaveWeaponIcons"/> uses it.
    /// </summary>
    [GeneratedRegex("skyisland")]
    private static partial Regex TestRegex();

    /// <summary>
    /// Matches .uasset paths under Pal/Content/Pal/Blueprint and Pal/Content/Pal/DataTable. Only the commented-out
    /// asset search in <see cref="SaveWeaponIcons"/> uses it.
    /// </summary>
    [GeneratedRegex(@"^Pal/Content/Pal/(Blueprint|DataTable)/.+?\.uasset$", RegexOptions.ExplicitCapture)]
    private static partial Regex TestBlueprintRegex();

    /// <summary>
    /// Creates the app data folder and checks that Pal-Windows.pak exists at the path that
    /// <see cref="ArchivePath(string)"/> returns for <paramref name="installationDirectory"/>.
    /// </summary>
    /// <param name="installationDirectory">The Palworld installation folder to check.</param>
    /// <returns><see langword="true"/> when Pal-Windows.pak exists in the installation folder.</returns>
    public static bool VerifyInstallationFolder(string installationDirectory) {
        Directory.CreateDirectory(appDataPath);
        return File.Exists(ArchivePath(installationDirectory));
    }

    /// <summary>
    /// Updates and copies resources from the Pal-Windows.pak and Resource.resx to the user's system.
    /// </summary>
    /// <param name="archivePath">Path of the Pal-Windows.pak to mount.</param>
    /// <param name="savedGameVersion">The game version saved by the last run.</param>
    /// <param name="savedAssetVersion">The asset version of the resource files extracted by an earlier run.</param>
    /// <param name="autoReplaceOldFiles">
    /// Whether to overwrite the extracted resource files when <paramref name="savedAssetVersion"/> is lower than
    /// <see cref="ASSET_VERSION"/>.
    /// </param>
    /// <returns>A <see cref="VfsFileProvider"/> with files created from Pal-Windows.pak.</returns>
    public static async Task<VfsFileProvider> Initialize(string archivePath, string savedGameVersion,
        float savedAssetVersion, bool autoReplaceOldFiles) {
        bool replaceAssets = savedAssetVersion < ASSET_VERSION && autoReplaceOldFiles;
        ExtractResources(replaceAssets);

        OodleHelper.Initialize(AppDataPath("oo2core_9_win64.dll"));
        ZlibHelper.Initialize(AppDataPath("zlib-ng2.dll"));

        await using VfsFileProvider fileProvider = new() {
            MappingsContainer = new FileUsmapTypeMappingsProvider(AppDataPath("Mappings.usmap"))
        };

        fileProvider.RegisterVfs(archivePath);
        fileProvider.Initialize();
        fileProvider.Mount();
        string gameVersion = ReadGameVersion(fileProvider, savedGameVersion);

        bool gameUpdated = fileProvider.GameVersionUpdated = gameVersion != savedGameVersion;
        fileProvider.GameVersion = gameVersion;

        SaveWeaponIcons(fileProvider, gameUpdated);

        //foreach ((string found, _) in palEggSpawnsReferenced) {
        //    Console.WriteLine(found);
        //}

        return fileProvider;
    }

    /// <summary>
    /// Writes each file listed in the embedded Resource.resx, except Resource.resx itself, to its path in the app data
    /// folder, creating its folder. An existing file is overwritten only when <paramref name="replaceAssets"/> is
    /// <see langword="true"/>.
    /// </summary>
    /// <param name="replaceAssets">Whether to overwrite files that already exist.</param>
    private static void ExtractResources(bool replaceAssets) {
        XmlDocument xmlDoc = new();
        ResourceManager resources = new("PalworldRandomizer.Resources.Resource", typeof(UAssetData).Assembly);
        xmlDoc.LoadXml(resources.GetString("Resource.resx")!);

        foreach (XmlNode resource in xmlDoc.DocumentElement!.SelectNodes("data")!.Cast<XmlNode>()) {
            string name = resource.Attributes!["name"]!.InnerText;

            if (name == "Resource.resx") {
                continue;
            }

            string filename = AppDataPath(resource.SelectSingleNode("value")!.InnerText[
                ..resource.SelectSingleNode("value")!.InnerText.IndexOf(';')]
                .Replace('\\', Path.DirectorySeparatorChar));
            Directory.CreateDirectory(Path.GetDirectoryName(filename)!);

            if (replaceAssets || !File.Exists(filename)) {
                File.WriteAllBytes(filename, (byte[])resources.GetObject(name)!);
            }
        }
    }

    /// <summary>
    /// Returns the project version in the archive's DefaultGame.ini, or <paramref name="savedGameVersion"/> when
    /// <paramref name="fileProvider"/> cannot read that file.
    /// </summary>
    /// <param name="fileProvider">Provider with the archive mounted.</param>
    /// <param name="savedGameVersion">The game version saved by the last run.</param>
    private static string ReadGameVersion(VfsFileProvider fileProvider, string savedGameVersion) {
        string gameVersion = savedGameVersion;

        if (fileProvider.TrySaveAsset("Pal/Config/DefaultGame.ini", out byte[]? gameIni)) {
            IniData iniData = new IniDataParser(new() { AllowDuplicateKeys = true })
                .Parse(Encoding.ASCII.GetString(gameIni));
            gameVersion = iniData["/Script/EngineSettings.GeneralProjectSettings"]["ProjectVersion"];
        }

        return gameVersion;
    }

    /// <summary>
    /// Creates the icon folders and saves each weapon icon texture in <paramref name="fileProvider"/> as a PNG file in
    /// the weapon icon folder.
    /// </summary>
    /// <param name="fileProvider">Provider with the archive mounted.</param>
    /// <param name="gameUpdated">Whether to overwrite PNG files that already exist.</param>
    private static void SaveWeaponIcons(VfsFileProvider fileProvider, bool gameUpdated) {
        Directory.CreateDirectory(PalIconPath());
        Directory.CreateDirectory(PalIconPath("Human"));
        Directory.CreateDirectory(NpcIconPath());
        Directory.CreateDirectory(WeaponIconPath());

        var threadLock = new Lock();

        //ConcurrentDictionary<string, byte> palEggSpawnsReferenced = new();
        Parallel.ForEach(fileProvider.Files, keyValuePair => {
            (string key, var value) = keyValuePair;

            if (WeaponIconRegex().IsMatch(key)) {
                lock (threadLock) {
                    fileProvider.SaveTexturePng(key, WeaponIconPath(), gameUpdated);
                }
            }
            //else if (TestBlueprintRegex().IsMatch(key)
            //    && TestRegex().IsMatch(JsonConvert.SerializeObject(fileProvider.LoadAsset(key)))) {
            //    palEggSpawnsReferenced.TryAdd(key, 0);
            //}

        });
    }

    /// <summary>
    /// Appends the current time and <paramref name="exception"/> to error-log.txt in the app data folder. A file error
    /// while writing goes to standard error.
    /// </summary>
    public static void LogException(Exception exception) {
        try {
            File.AppendAllText(UAssetData.AppDataPath("error-log.txt"),
                ErrorLogEntry(DateTime.Now.ToString(), exception));
        } catch (IOException writeFailure) {
            Console.Error.WriteLine(writeFailure.Message);
        } catch (UnauthorizedAccessException writeFailure) {
            Console.Error.WriteLine(writeFailure.Message);
        }
    }

    /// <summary>
    /// The text of one error log entry: <paramref name="time"/>, then <paramref name="exception"/>, then empty lines.
    /// </summary>
    public static string ErrorLogEntry(string time, Exception exception) => $"{time}\n{exception}\n\n\n";

    /// <summary>
    /// Returns <paramref name="path"/> appended to the app data folder, or the folder itself when no path is given.
    /// </summary>
    public static string AppDataPath(string path = "") => Path.Combine(appDataPath, path);
    /// <summary>
    /// Returns <paramref name="path"/> inside the Assets folder of the app data folder, or the folder itself when no
    /// path is given.
    /// </summary>
    public static string AssetsPath(string path = "") => AppDataPath(Path.Combine("Assets", path));
    //public static string PalSpawnerPath(string path = "") => AssetsPath(@"PalSpawner" + PathSeparator(path));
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
    /// Returns <paramref name="path"/> inside the Images\PalIcon folder, or the folder itself when no path is given.
    /// </summary>
    public static string PalIconPath(string path = "") => ImagesPath(Path.Combine("PalIcon", path));
    /// <summary>
    /// Returns <paramref name="path"/> inside the Images\NPC folder, or the folder itself when no path is given.
    /// </summary>
    public static string NpcIconPath(string path = "") => ImagesPath(Path.Combine("NPC", path));
    /// <summary>
    /// Returns <paramref name="path"/> inside the Images\InventoryItemIcon folder, where the weapon icons go, or the
    /// folder itself when no path is given.
    /// </summary>
    public static string WeaponIconPath(string path = "") => ImagesPath(Path.Combine("InventoryItemIcon", path));
    /// <summary>
    /// Returns <paramref name="path"/> inside the Imports folder of the app data folder, or the folder itself when no
    /// path is given.
    /// </summary>
    public static string ImportsPath(string path = "") => AppDataPath(Path.Combine("Imports", path));
}