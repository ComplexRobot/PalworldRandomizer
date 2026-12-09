using System.IO;
using System.Resources;
using System.Text;
using System.Text.RegularExpressions;
using System.Xml;
using CUE4Parse.Compression;
using CUE4Parse.MappingsProvider.Usmap;
#if DEBUG
using CUE4Parse.UE4.Assets.Objects;
using CUE4Parse.UE4.Objects.UObject;
#endif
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
    /// Palworld installation folder, set by <see cref="VerifyInstallationFolder"/>. Starts as the default Steam
    /// location.
    /// </summary>
    public static string InstallationDirectory { set; get; }
        = @"C:\Program Files (x86)\Steam\steamapps\common\Palworld";
    /// <summary>
    /// Path of Pal-Windows.pak. <see cref="VerifyInstallationFolder"/> rebuilds it from
    /// <see cref="InstallationDirectory"/>.
    /// </summary>
    public static string ArchivePath { set; get; }
        = @"C:\Program Files (x86)\Steam\steamapps\common\Palworld\Pal\Content\Paks\Pal-Windows.pak";
    /// <summary>
    /// Game version. <see cref="Initialize"/> sets it to the saved game version it is given, then replaces it with the
    /// project version in the archive's DefaultGame.ini when that file is found.
    /// </summary>
    public static string GameVersion { set; get; } = "0.0.0.0";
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
    /// Matches the text "skyisland". Only the commented-out asset search in <see cref="Initialize"/> uses it.
    /// </summary>
    [GeneratedRegex("skyisland")]
    private static partial Regex TestRegex();

    /// <summary>
    /// Matches .uasset paths under Pal/Content/Pal/Blueprint and Pal/Content/Pal/DataTable. Only the commented-out
    /// asset search in <see cref="Initialize"/> uses it.
    /// </summary>
    [GeneratedRegex(@"^Pal/Content/Pal/(Blueprint|DataTable)/.+?\.uasset$", RegexOptions.ExplicitCapture)]
    private static partial Regex TestBlueprintRegex();

    /// <summary>
    /// Creates the app data folder, sets <see cref="InstallationDirectory"/> to
    /// <paramref name="installationDirectory"/>, and checks that Pal-Windows.pak exists in it.
    /// </summary>
    /// <param name="installationDirectory">The Palworld installation folder to check.</param>
    /// <returns><see langword="true"/> when Pal-Windows.pak exists in the installation folder.</returns>
    public static bool VerifyInstallationFolder(string installationDirectory) {
        Directory.CreateDirectory(appDataPath);
        InstallationDirectory = installationDirectory;
        ArchivePath = Path.Combine(InstallationDirectory, "Pal", "Content", "Paks", "Pal-Windows.pak");
        return File.Exists(ArchivePath);
    }

    /// <summary>
    /// Updates and copies resources from the Pal-Windows.pak and Resource.resx to the user's system.
    /// </summary>
    /// <param name="savedGameVersion">The game version saved by the last run.</param>
    /// <param name="savedAssetVersion">The asset version of the resource files extracted by an earlier run.</param>
    /// <param name="autoReplaceOldFiles">
    /// Whether to overwrite the extracted resource files when <paramref name="savedAssetVersion"/> is lower than
    /// <see cref="ASSET_VERSION"/>.
    /// </param>
    /// <returns>A <see cref="VfsFileProvider"/> with files created from Pal-Windows.pak.</returns>
    public static async Task<VfsFileProvider> Initialize(string savedGameVersion, float savedAssetVersion,
        bool autoReplaceOldFiles) {
        GameVersion = savedGameVersion;
        bool replaceAssets = savedAssetVersion < ASSET_VERSION && autoReplaceOldFiles;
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

        OodleHelper.Initialize(AppDataPath("oo2core_9_win64.dll"));
        ZlibHelper.Initialize(AppDataPath("zlib-ng2.dll"));

        await using VfsFileProvider fileProvider = new() {
            MappingsContainer = new FileUsmapTypeMappingsProvider(AppDataPath("Mappings.usmap"))
        };

        fileProvider.RegisterVfs(ArchivePath);
        fileProvider.Initialize();
        fileProvider.Mount();
        string gameVersion = GameVersion;

        if (fileProvider.TrySaveAsset("Pal/Config/DefaultGame.ini", out byte[]? gameIni)) {
            IniData iniData = new IniDataParser(new() { AllowDuplicateKeys = true })
                .Parse(Encoding.ASCII.GetString(gameIni));
            gameVersion = iniData["/Script/EngineSettings.GeneralProjectSettings"]["ProjectVersion"];
        }

        bool gameUpdated = fileProvider.GameVersionUpdated = gameVersion != GameVersion;
        GameVersion = gameVersion;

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

        //foreach ((string found, _) in palEggSpawnsReferenced) {
        //    Console.WriteLine(found);
        //}

        return fileProvider;
    }

    /// <summary>
    /// Appends the current time and <paramref name="exception"/> to error-log.txt in the app data folder. A file error
    /// while writing goes to standard error.
    /// </summary>
    public static void LogException(Exception exception) {
        try {
            File.AppendAllText(UAssetData.AppDataPath("error-log.txt"),
                $"{DateTime.Now}\n{exception}\n\n\n");
        } catch (IOException writeFailure) {
            Console.Error.WriteLine(writeFailure.Message);
        } catch (UnauthorizedAccessException writeFailure) {
            Console.Error.WriteLine(writeFailure.Message);
        }
    }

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

#if DEBUG
    // Example: PrintClassDefinition("CharacterData", "DT_PalMonsterParameter.uasset", fileProvider);
    /// <summary>
    /// Writes to the console the C# source of a <see cref="StructData"/> class with one property for each name, enum,
    /// string, bool, int and float property of the first row of a data table. Struct properties are skipped; any
    /// other property type throws. <see cref="CharacterData"/> was generated this way.
    /// </summary>
    /// <param name="name">Name of the class to generate.</param>
    /// <param name="path">Path of the data table asset.</param>
    /// <param name="fileProvider">Provider that loads the data table.</param>
    public static void PrintClassDefinition(string name, string path, VfsFileProvider fileProvider) {
        Console.WriteLine("// Auto-generated with function PrintClassDefinition");
        Console.WriteLine($"public class {name}(List<FPropertyTag> properties) : StructData\n{{");
        Dictionary<FName, FStructFallback> rowMap = fileProvider.LoadDataTable(path);

        foreach (FStructFallback structData in rowMap.Values) {
            for (int i = 0; i < structData.Properties.Count; ++i) {
                FPropertyTag propertyData = structData.Properties[i];

                switch (propertyData.PropertyType.Text) {
                    case "NameProperty":
                    case "EnumProperty":
                    case "StrProperty":
                        Console.Write($"    public string?");
                        break;
                    case "BoolProperty":
                        Console.Write("    public bool");
                        break;
                    case "IntProperty":
                        Console.Write("    public int");
                        break;
                    case "FloatProperty":
                        Console.Write("    public float");
                        break;
                    // Skipping structs
                    case "StructProperty":
                        continue;
                    default:
                        throw new Exception($"Unknown data type '{propertyData.PropertyType.Text}'.");
                }

                Console.Write($" {propertyData.Name.Text} {{ get; set; }} = ");

                switch (propertyData.PropertyType.Text) {
                    case "NameProperty":
                    case "EnumProperty":
                        Console.Write($"NullCheck(");
                        break;
                }

                Console.Write(
                    $"(({propertyData.PropertyType.Text})"
                        + $"FindProp(properties, \"{propertyData.Name.Text}\").Tag!).Value");

                switch (propertyData.PropertyType.Text) {
                    case "NameProperty":
                        Console.WriteLine($");");
                        break;
                    case "EnumProperty":
                        Console.WriteLine($")?.SubstringAfterLast(':');");
                        break;
                    case "StrProperty":
                    case "BoolProperty":
                    case "IntProperty":
                    case "FloatProperty":
                        Console.WriteLine($";");
                        break;
                    default:
                        throw new Exception($"Unknown data type '{propertyData.PropertyType.Text}'.");
                }
            }

            break;
        }

        Console.WriteLine("}");
    }
#endif
}