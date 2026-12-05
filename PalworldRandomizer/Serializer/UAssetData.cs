using System.IO;
using System.Text;
using System.Text.RegularExpressions;
using System.Xml;
using CUE4Parse.Compression;
using CUE4Parse.MappingsProvider.Usmap;
using CUE4Parse.UE4.Assets.Objects;
using CUE4Parse.UE4.Assets.Objects.Properties;
using CUE4Parse.UE4.Objects.UObject;
using CUE4Parse.Utils;
using IniParser.Model;
using IniParser.Parser;
using PalworldRandomizer.Resources;
using PalworldRandomizer.Window;

namespace PalworldRandomizer.Serializer;

/// <summary>
/// Finds the Palworld installation, extracts the app's bundled resources and game assets into the app data folder,
/// and builds the paths of the files kept there.
/// </summary>
public static partial class UAssetData {
    /// <summary>
    /// Version of the extracted resource files. <see cref="Initialize"/> overwrites them when the config holds a
    /// lower asset version and automatic replacement of old files is on.
    /// </summary>
    public const float ASSET_VERSION = 11;
    /// <summary>
    /// Palworld installation folder, set from the config. Starts as the default Steam location.
    /// </summary>
    public static string InstallationDirectory { set; get; }
        = @"C:\Program Files (x86)\Steam\steamapps\common\Palworld";
    /// <summary>
    /// Path of Pal-Windows.pak. <see cref="VerifyInstallationFolder"/> and <see cref="Initialize"/> rebuild it from
    /// <see cref="InstallationDirectory"/>.
    /// </summary>
    public static string ArchivePath { set; get; }
        = @"C:\Program Files (x86)\Steam\steamapps\common\Palworld\Pal\Content\Paks\Pal-Windows.pak";
    /// <summary>
    /// Game version. <see cref="Initialize"/> loads it from the config, then replaces it with the project version in
    /// the archive's DefaultGame.ini when that file is found.
    /// </summary>
    public static string GameVersion { set; get; } = "0.0.0.0";
    /// <summary>
    /// The app data folder, %LOCALAPPDATA%\Palworld-Randomizer\ with a trailing backslash. Set by
    /// <see cref="VerifyInstallationFolder"/>; null before that.
    /// </summary>
    private static string? appDataPath;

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
    /// Creates the app data folder, loads the installation folder from the config into the settings page, and checks
    /// that Pal-Windows.pak exists in it. Shows <paramref name="settingsWindow"/> when it does not.
    /// </summary>
    /// <returns><see langword="true"/> when Pal-Windows.pak exists in the installation folder.</returns>
    public static bool VerifyInstallationFolder(AppWindow settingsWindow) {
        appDataPath = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);

        if (!appDataPath.EndsWith('\\')) {
            appDataPath += '\\';
        }

        appDataPath += @"Palworld-Randomizer\";
        Directory.CreateDirectory(appDataPath);
        ConfigData config = SharedWindow.GetConfig();
        SettingsPage.Instance.installationFolderTextbox.Text = InstallationDirectory = config.InstallationDirectory;
        ArchivePath = InstallationDirectory + @"\Pal\Content\Paks\Pal-Windows.pak";

        if (!File.Exists(ArchivePath)) {
            settingsWindow.ShowClean();
            return false;
        }

        return true;
    }

    /// <summary>
    /// Updates and copies resources from the Pal-Windows.pak and Resource.resx to the user's system.
    /// </summary>
    /// <returns>A <see cref="VfsFileProvider"/> with files created from Pal-Windows.pak.</returns>
    public static async Task<VfsFileProvider> Initialize() {
        ConfigData config = SharedWindow.GetConfig();
        SettingsPage.Instance.installationFolderTextbox.Text = InstallationDirectory = config.InstallationDirectory;
        GameVersion = config.GameVersion;
        ArchivePath = InstallationDirectory + @"\Pal\Content\Paks\Pal-Windows.pak";
        bool replaceAssets = config.AssetVersion < ASSET_VERSION && config.AutoReplaceOldFiles;
        config.AssetVersion = ASSET_VERSION;
        XmlDocument xmlDoc = new();
        xmlDoc.LoadXml(Resource.Resource_resx);

        foreach (XmlNode resource in xmlDoc.DocumentElement!.SelectNodes("data")!.Cast<XmlNode>()) {
            string name = resource.Attributes!["name"]!.InnerText;

            if (name == "Resource.resx") {
                continue;
            }

            string filename = AppDataPath(resource.SelectSingleNode("value")!.InnerText[
                ..resource.SelectSingleNode("value")!.InnerText.IndexOf(';')]);
            Directory.CreateDirectory(Path.GetDirectoryName(filename)!);

            if (replaceAssets || !File.Exists(filename)) {
                File.WriteAllBytes(filename, (byte[])Resource.ResourceManager.GetObject(name)!);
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
        config.GameVersion = GameVersion = gameVersion;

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

        SharedWindow.SaveConfig(config);
        return fileProvider;
    }

    /// <summary>
    /// Returns <paramref name="path"/> appended to the app data folder, or the folder itself when no path is given.
    /// </summary>
    public static string AppDataPath(string path = null!) => appDataPath + path;
    /// <summary>
    /// Returns <paramref name="path"/> with a backslash in front, or null when it is empty.
    /// </summary>
    public static string? PathSeparator(string path) => path.Length > 0 ? '\\' + path : null;
    /// <summary>
    /// Returns <paramref name="path"/> inside the Assets folder of the app data folder, or the folder itself when no
    /// path is given.
    /// </summary>
    public static string AssetsPath(string path = "") => AppDataPath(@"Assets" + PathSeparator(path));
    //public static string PalSpawnerPath(string path = "") => AssetsPath(@"PalSpawner" + PathSeparator(path));
    /// <summary>
    /// Returns the same path as <see cref="AssetsPath"/>: the spawner files sit directly in the Assets folder.
    /// </summary>
    public static string PalSpawnerPath(string path = "") => AssetsPath(path);
    /// <summary>
    /// Returns <paramref name="path"/> inside the Assets\PalEgg folder, or the folder itself when no path is given.
    /// </summary>
    public static string PalEggPath(string path = "") => AssetsPath(@"PalEgg" + PathSeparator(path));
    /// <summary>
    /// Returns <paramref name="path"/> inside the Data folder of the app data folder, or the folder itself when no
    /// path is given.
    /// </summary>
    public static string DataPath(string path = "") => AppDataPath(@"Data" + PathSeparator(path));
    /// <summary>
    /// Returns <paramref name="path"/> inside the Images folder of the app data folder, or the folder itself when no
    /// path is given.
    /// </summary>
    public static string ImagesPath(string path = "") => AppDataPath(@"Images" + PathSeparator(path));
    /// <summary>
    /// Returns <paramref name="path"/> inside the Images\PalIcon folder, or the folder itself when no path is given.
    /// </summary>
    public static string PalIconPath(string path = "") => ImagesPath(@"PalIcon" + PathSeparator(path));
    /// <summary>
    /// Returns <paramref name="path"/> inside the Images\NPC folder, or the folder itself when no path is given.
    /// </summary>
    public static string NpcIconPath(string path = "") => ImagesPath(@"NPC" + PathSeparator(path));
    /// <summary>
    /// Returns <paramref name="path"/> inside the Images\InventoryItemIcon folder, where the weapon icons go, or the
    /// folder itself when no path is given.
    /// </summary>
    public static string WeaponIconPath(string path = "") => ImagesPath(@"InventoryItemIcon" + PathSeparator(path));
    /// <summary>
    /// Returns <paramref name="path"/> inside the Imports folder of the app data folder, or the folder itself when no
    /// path is given.
    /// </summary>
    public static string ImportsPath(string path = "") => AppDataPath(@"Imports" + PathSeparator(path));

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

/// <summary>
/// Base class for types whose properties are read from the property list of a data table row.
/// </summary>
public abstract class StructData {
    /// <summary>
    /// Returns the property whose name equals <paramref name="name"/>, ignoring case, or null when there is none.
    /// </summary>
    protected static FPropertyTag FindProp(List<FPropertyTag> properties, string name)
        => properties.Find(p => string.Equals(p.Name.Text, name, StringComparison.OrdinalIgnoreCase))!;

    /// <summary>
    /// Returns the text of <paramref name="fName"/>, or null when it is None.
    /// </summary>
    protected static string? NullCheck(FName fName) => fName.IsNone ? null : fName.Text;
}

// Auto-generated with function PrintClassDefinition
/// <summary>
/// One row of the DT_PalMonsterParameter or DT_PalHumanParameter data table. Each property is read from the column of
/// the same name when the object is built. Name columns that hold None become null, and enum values lose their enum
/// type prefix.
/// </summary>
public class CharacterData(List<FPropertyTag> properties) : StructData {
    /// <summary>ID of the text that replaces the character's default name; null when the column is None.</summary>
    public string? OverrideNameTextID { get; set; }
        = NullCheck(((NameProperty)FindProp(properties, "OverrideNameTextID").Tag!).Value);
    /// <summary>ID of the text placed before the character's name; null when the column is None.</summary>
    public string? NamePrefixID { get; set; }
        = NullCheck(((NameProperty)FindProp(properties, "NamePrefixID").Tag!).Value);
    /// <summary>ID of the text that replaces the partner skill's name; null when the column is None.</summary>
    public string? OverridePartnerSkillNameTextID { get; set; }
        = NullCheck(((NameProperty)FindProp(properties, "OverridePartnerSkillNameTextID").Tag!).Value);
    /// <summary>ID of the text that replaces the partner skill's description; null when the column is None.</summary>
    public string? OverridePartnerSkillDescTextID { get; set; }
        = NullCheck(((NameProperty)FindProp(properties, "OverridePartnerSkillDescTextID").Tag!).Value);
    /// <summary><see langword="true"/> for a pal, <see langword="false"/> for a human character.</summary>
    public bool IsPal { get; set; } = ((BoolProperty)FindProp(properties, "IsPal").Tag!).Value;
    /// <summary>Species ID from the tribe enum, without the enum type prefix.</summary>
    public string? Tribe { get; set; }
        = NullCheck(((EnumProperty)FindProp(properties, "Tribe").Tag!).Value)?.SubstringAfterLast(':');
    /// <summary>Name of the blueprint class the character uses; null when the column is None.</summary>
    public string? BPClass { get; set; } = NullCheck(((NameProperty)FindProp(properties, "BPClass").Tag!).Value);
    /// <summary>Number of the character in the Paldeck (Zukan).</summary>
    public int ZukanIndex { get; set; } = ((IntProperty)FindProp(properties, "ZukanIndex").Tag!).Value;
    /// <summary>Letter or text appended to the Paldeck number to tell variants apart.</summary>
    public string? ZukanIndexSuffix { get; set; } = ((StrProperty)FindProp(properties, "ZukanIndexSuffix").Tag!).Value;
    /// <summary>Size category enum value, without the enum type prefix.</summary>
    public string? Size { get; set; }
        = NullCheck(((EnumProperty)FindProp(properties, "Size").Tag!).Value)?.SubstringAfterLast(':');
    /// <summary>Rarity value of the character.</summary>
    public int Rarity { get; set; } = ((IntProperty)FindProp(properties, "Rarity").Tag!).Value;
    /// <summary>First element type enum value, without the enum type prefix.</summary>
    public string? ElementType1 { get; set; }
        = NullCheck(((EnumProperty)FindProp(properties, "ElementType1").Tag!).Value)?.SubstringAfterLast(':');
    /// <summary>Second element type enum value, without the enum type prefix.</summary>
    public string? ElementType2 { get; set; }
        = NullCheck(((EnumProperty)FindProp(properties, "ElementType2").Tag!).Value)?.SubstringAfterLast(':');
    /// <summary>Body type category enum value, without the enum type prefix.</summary>
    public string? GenusCategory { get; set; }
        = NullCheck(((EnumProperty)FindProp(properties, "GenusCategory").Tag!).Value)?.SubstringAfterLast(':');
    /// <summary>Faction enum value, without the enum type prefix.</summary>
    public string? Organization { get; set; }
        = NullCheck(((EnumProperty)FindProp(properties, "Organization").Tag!).Value)?.SubstringAfterLast(':');
    /// <summary>Weapon type enum value, without the enum type prefix.</summary>
    public string? Weapon { get; set; }
        = NullCheck(((EnumProperty)FindProp(properties, "Weapon").Tag!).Value)?.SubstringAfterLast(':');
    /// <summary>Whether the character holds a weapon.</summary>
    public bool WeaponEquip { get; set; } = ((BoolProperty)FindProp(properties, "WeaponEquip").Tag!).Value;
    /// <summary>Base health stat.</summary>
    public int Hp { get; set; } = ((IntProperty)FindProp(properties, "Hp").Tag!).Value;
    /// <summary>Base melee attack stat.</summary>
    public int MeleeAttack { get; set; } = ((IntProperty)FindProp(properties, "MeleeAttack").Tag!).Value;
    /// <summary>Base ranged attack stat.</summary>
    public int ShotAttack { get; set; } = ((IntProperty)FindProp(properties, "ShotAttack").Tag!).Value;
    /// <summary>Base defense stat.</summary>
    public int Defense { get; set; } = ((IntProperty)FindProp(properties, "Defense").Tag!).Value;
    /// <summary>Base support stat.</summary>
    public int Support { get; set; } = ((IntProperty)FindProp(properties, "Support").Tag!).Value;
    /// <summary>Base work speed stat.</summary>
    public int CraftSpeed { get; set; } = ((IntProperty)FindProp(properties, "CraftSpeed").Tag!).Value;
    /// <summary>Value of the row's Friendship_HP column, a health factor tied to the friendship level.</summary>
    public float Friendship_HP { get; set; } = ((FloatProperty)FindProp(properties, "Friendship_HP").Tag!).Value;
    /// <summary>
    /// Value of the row's Friendship_ShotAttack column, a ranged attack factor tied to the friendship level.
    /// </summary>
    public float Friendship_ShotAttack { get; set; }
        = ((FloatProperty)FindProp(properties, "Friendship_ShotAttack").Tag!).Value;
    /// <summary>Value of the row's Friendship_Defense column, a defense factor tied to the friendship level.</summary>
    public float Friendship_Defense { get; set; }
        = ((FloatProperty)FindProp(properties, "Friendship_Defense").Tag!).Value;
    /// <summary>
    /// Value of the row's Friendship_CraftSpeed column, a work speed factor tied to the friendship level.
    /// </summary>
    public float Friendship_CraftSpeed { get; set; }
        = ((FloatProperty)FindProp(properties, "Friendship_CraftSpeed").Tag!).Value;
    /// <summary>Multiplier on maximum health when the character is an enemy.</summary>
    public float EnemyMaxHPRate { get; set; } = ((FloatProperty)FindProp(properties, "EnemyMaxHPRate").Tag!).Value;
    /// <summary>Multiplier on damage the character takes as an enemy.</summary>
    public float EnemyReceiveDamageRate { get; set; }
        = ((FloatProperty)FindProp(properties, "EnemyReceiveDamageRate").Tag!).Value;
    /// <summary>Multiplier on damage the character deals as an enemy.</summary>
    public float EnemyInflictDamageRate { get; set; }
        = ((FloatProperty)FindProp(properties, "EnemyInflictDamageRate").Tag!).Value;
    /// <summary>Multiplier on the cooldown of the character's active skills (Waza) as an enemy.</summary>
    public float EnemyWazaCoolTimeRate { get; set; }
        = ((FloatProperty)FindProp(properties, "EnemyWazaCoolTimeRate").Tag!).Value;
    /// <summary>Correction factor applied to the capture rate.</summary>
    public float CaptureRateCorrect { get; set; }
        = ((FloatProperty)FindProp(properties, "CaptureRateCorrect").Tag!).Value;
    /// <summary>Multiplier on the experience the character gives.</summary>
    public float ExpRatio { get; set; } = ((FloatProperty)FindProp(properties, "ExpRatio").Tag!).Value;
    /// <summary>Trade price of the character.</summary>
    public float Price { get; set; } = ((FloatProperty)FindProp(properties, "Price").Tag!).Value;
    /// <summary>Rate at which the character's status effect resistance rises.</summary>
    public float StatusResistUpRate { get; set; }
        = ((FloatProperty)FindProp(properties, "StatusResistUpRate").Tag!).Value;
    /// <summary>Name of the AI response setting. The randomizer treats "Kill_All" as a hostile human.</summary>
    public string? AIResponse { get; set; } = NullCheck(((NameProperty)FindProp(properties, "AIResponse").Tag!).Value);
    /// <summary>
    /// Name of the AI setting for how the character reacts to what it sees; null when the column is None.
    /// </summary>
    public string? AISightResponse { get; set; }
        = NullCheck(((NameProperty)FindProp(properties, "AISightResponse").Tag!).Value);
    /// <summary>Slow walking speed.</summary>
    public int SlowWalkSpeed { get; set; } = ((IntProperty)FindProp(properties, "SlowWalkSpeed").Tag!).Value;
    /// <summary>Walking speed.</summary>
    public int WalkSpeed { get; set; } = ((IntProperty)FindProp(properties, "WalkSpeed").Tag!).Value;
    /// <summary>Running speed.</summary>
    public int RunSpeed { get; set; } = ((IntProperty)FindProp(properties, "RunSpeed").Tag!).Value;
    /// <summary>Sprint speed while ridden.</summary>
    public int RideSprintSpeed { get; set; } = ((IntProperty)FindProp(properties, "RideSprintSpeed").Tag!).Value;
    /// <summary>Movement speed while carrying items.</summary>
    public int TransportSpeed { get; set; } = ((IntProperty)FindProp(properties, "TransportSpeed").Tag!).Value;
    /// <summary>Swimming speed.</summary>
    public int SwimSpeed { get; set; } = ((IntProperty)FindProp(properties, "SwimSpeed").Tag!).Value;
    /// <summary>Swimming speed while dashing.</summary>
    public int SwimDashSpeed { get; set; } = ((IntProperty)FindProp(properties, "SwimDashSpeed").Tag!).Value;
    /// <summary>Whether the row is a boss variant of the character.</summary>
    public bool IsBoss { get; set; } = ((BoolProperty)FindProp(properties, "IsBoss").Tag!).Value;
    /// <summary>Whether the character is a tower boss.</summary>
    public bool IsTowerBoss { get; set; } = ((BoolProperty)FindProp(properties, "IsTowerBoss").Tag!).Value;
    /// <summary>Whether the character is a raid boss.</summary>
    public bool IsRaidBoss { get; set; } = ((BoolProperty)FindProp(properties, "IsRaidBoss").Tag!).Value;
    /// <summary>Whether the boss health bar is shown for the character.</summary>
    public bool UseBossHPGauge { get; set; } = ((BoolProperty)FindProp(properties, "UseBossHPGauge").Tag!).Value;
    /// <summary>Battle music enum value, without the enum type prefix.</summary>
    public string? BattleBGM { get; set; }
        = NullCheck(((EnumProperty)FindProp(properties, "BattleBGM").Tag!).Value)?.SubstringAfterLast(':');
    /// <summary>Whether the character ignores flinching.</summary>
    public bool IgnoreLeanBack { get; set; } = ((BoolProperty)FindProp(properties, "IgnoreLeanBack").Tag!).Value;
    /// <summary>Whether the character ignores being knocked away.</summary>
    public bool IgnoreBlowAway { get; set; } = ((BoolProperty)FindProp(properties, "IgnoreBlowAway").Tag!).Value;
    /// <summary>Whether the character ignores stuns.</summary>
    public bool IgnoreStun { get; set; } = ((BoolProperty)FindProp(properties, "IgnoreStun").Tag!).Value;
    /// <summary>Maximum fullness of the character's stomach.</summary>
    public int MaxFullStomach { get; set; } = ((IntProperty)FindProp(properties, "MaxFullStomach").Tag!).Value;
    /// <summary>Rate at which the character's fullness decreases.</summary>
    public float FullStomachDecreaseRate { get; set; }
        = ((FloatProperty)FindProp(properties, "FullStomachDecreaseRate").Tag!).Value;
    /// <summary>Amount of food the character eats.</summary>
    public int FoodAmount { get; set; } = ((IntProperty)FindProp(properties, "FoodAmount").Tag!).Value;
    /// <summary>Distance the character can see.</summary>
    public int ViewingDistance { get; set; } = ((IntProperty)FindProp(properties, "ViewingDistance").Tag!).Value;
    /// <summary>Angle of the character's field of view.</summary>
    public int ViewingAngle { get; set; } = ((IntProperty)FindProp(properties, "ViewingAngle").Tag!).Value;
    /// <summary>Factor for how well the character hears.</summary>
    public float HearingRate { get; set; } = ((FloatProperty)FindProp(properties, "HearingRate").Tag!).Value;
    /// <summary>Value of the row's NooseTrap flag.</summary>
    public bool NooseTrap { get; set; } = ((BoolProperty)FindProp(properties, "NooseTrap").Tag!).Value;
    /// <summary>Whether the character is active at night.</summary>
    public bool Nocturnal { get; set; } = ((BoolProperty)FindProp(properties, "Nocturnal").Tag!).Value;
    /// <summary>Value of the row's BiologicalGrade column.</summary>
    public int BiologicalGrade { get; set; } = ((IntProperty)FindProp(properties, "BiologicalGrade").Tag!).Value;
    /// <summary>Value of the row's Predator flag.</summary>
    public bool Predator { get; set; } = ((BoolProperty)FindProp(properties, "Predator").Tag!).Value;
    /// <summary>Value of the row's Edible flag.</summary>
    public bool Edible { get; set; } = ((BoolProperty)FindProp(properties, "Edible").Tag!).Value;
    /// <summary>Base stamina.</summary>
    public int Stamina { get; set; } = ((IntProperty)FindProp(properties, "Stamina").Tag!).Value;
    /// <summary>Chance, in percent, that the character is male.</summary>
    public int MaleProbability { get; set; } = ((IntProperty)FindProp(properties, "MaleProbability").Tag!).Value;
    /// <summary>Breeding rank used to work out the child of two parents.</summary>
    public int CombiRank { get; set; } = ((IntProperty)FindProp(properties, "CombiRank").Tag!).Value;
    /// <summary>Priority among characters that share a breeding rank.</summary>
    public int CombiDuplicatePriority { get; set; }
        = ((IntProperty)FindProp(properties, "CombiDuplicatePriority").Tag!).Value;
    /// <summary>Whether the character is left out of breeding results.</summary>
    public bool IgnoreCombi { get; set; } = ((BoolProperty)FindProp(properties, "IgnoreCombi").Tag!).Value;
    /// <summary>Half the height of the character's collision capsule.</summary>
    public float MeshCapsuleHalfHeight { get; set; }
        = ((FloatProperty)FindProp(properties, "MeshCapsuleHalfHeight").Tag!).Value;
    /// <summary>Radius of the character's collision capsule.</summary>
    public float MeshCapsuleRadius { get; set; }
        = ((FloatProperty)FindProp(properties, "MeshCapsuleRadius").Tag!).Value;
    /// <summary>Enum value of the character's best work type, without the enum type prefix.</summary>
    public string? BestWorkSuitability { get; set; }
        = NullCheck(((EnumProperty)FindProp(properties, "BestWorkSuitability").Tag!).Value)?.SubstringAfterLast(':');
    /// <summary>Level of the kindling work skill.</summary>
    public int WorkSuitability_EmitFlame { get; set; }
        = ((IntProperty)FindProp(properties, "WorkSuitability_EmitFlame").Tag!).Value;
    /// <summary>Level of the watering work skill.</summary>
    public int WorkSuitability_Watering { get; set; }
        = ((IntProperty)FindProp(properties, "WorkSuitability_Watering").Tag!).Value;
    /// <summary>Level of the planting work skill.</summary>
    public int WorkSuitability_Seeding { get; set; }
        = ((IntProperty)FindProp(properties, "WorkSuitability_Seeding").Tag!).Value;
    /// <summary>Level of the electricity generating work skill.</summary>
    public int WorkSuitability_GenerateElectricity { get; set; }
        = ((IntProperty)FindProp(properties, "WorkSuitability_GenerateElectricity").Tag!).Value;
    /// <summary>Level of the handiwork work skill.</summary>
    public int WorkSuitability_Handcraft { get; set; }
        = ((IntProperty)FindProp(properties, "WorkSuitability_Handcraft").Tag!).Value;
    /// <summary>Level of the gathering work skill.</summary>
    public int WorkSuitability_Collection { get; set; }
        = ((IntProperty)FindProp(properties, "WorkSuitability_Collection").Tag!).Value;
    /// <summary>Level of the lumbering work skill.</summary>
    public int WorkSuitability_Deforest { get; set; }
        = ((IntProperty)FindProp(properties, "WorkSuitability_Deforest").Tag!).Value;
    /// <summary>Level of the mining work skill.</summary>
    public int WorkSuitability_Mining { get; set; }
        = ((IntProperty)FindProp(properties, "WorkSuitability_Mining").Tag!).Value;
    /// <summary>Level of the oil extraction work skill.</summary>
    public int WorkSuitability_OilExtraction { get; set; }
        = ((IntProperty)FindProp(properties, "WorkSuitability_OilExtraction").Tag!).Value;
    /// <summary>Level of the medicine production work skill.</summary>
    public int WorkSuitability_ProductMedicine { get; set; }
        = ((IntProperty)FindProp(properties, "WorkSuitability_ProductMedicine").Tag!).Value;
    /// <summary>Level of the cooling work skill.</summary>
    public int WorkSuitability_Cool { get; set; }
        = ((IntProperty)FindProp(properties, "WorkSuitability_Cool").Tag!).Value;
    /// <summary>Level of the transporting work skill.</summary>
    public int WorkSuitability_Transport { get; set; }
        = ((IntProperty)FindProp(properties, "WorkSuitability_Transport").Tag!).Value;
    /// <summary>Level of the farming work skill.</summary>
    public int WorkSuitability_MonsterFarm { get; set; }
        = ((IntProperty)FindProp(properties, "WorkSuitability_MonsterFarm").Tag!).Value;
    /// <summary>First passive skill the character always has; null when the column is None.</summary>
    public string? PassiveSkill1 { get; set; }
        = NullCheck(((NameProperty)FindProp(properties, "PassiveSkill1").Tag!).Value);
    /// <summary>Second passive skill the character always has; null when the column is None.</summary>
    public string? PassiveSkill2 { get; set; }
        = NullCheck(((NameProperty)FindProp(properties, "PassiveSkill2").Tag!).Value);
    /// <summary>Third passive skill the character always has; null when the column is None.</summary>
    public string? PassiveSkill3 { get; set; }
        = NullCheck(((NameProperty)FindProp(properties, "PassiveSkill3").Tag!).Value);
    /// <summary>Fourth passive skill the character always has; null when the column is None.</summary>
    public string? PassiveSkill4 { get; set; }
        = NullCheck(((NameProperty)FindProp(properties, "PassiveSkill4").Tag!).Value);
    /// <summary>ID of the item given the first time the character is defeated; null when the column is None.</summary>
    public string? FirstDefeatRewardItemID { get; set; }
        = NullCheck(((NameProperty)FindProp(properties, "FirstDefeatRewardItemID").Tag!).Value);
}