using System.Text.RegularExpressions;
using CUE4Parse.UE4.Versions;

namespace PalworldRandomizer.Core.PalworldDefinitions;

/// <summary>
/// The engine version, names and paths of the game's archive that opening it and reading its tables depend on.
/// </summary>
public static partial class GameArchive {
    /// <summary>The Unreal Engine version the game's archive is built with.</summary>
    public const EGame EngineVersion = EGame.GAME_UE5_1;
    /// <summary>The name the archive is registered under. Its <c>.pak</c> ending picks the pak reader.</summary>
    public const string ArchiveName = "Pal-Windows.pak";
    /// <summary>The path of the ini file in the archive that holds the game version.</summary>
    public const string ConfigPath = "Pal/Config/DefaultGame.ini";
    /// <summary>The section of <see cref="ConfigPath"/> that holds the game version.</summary>
    public const string ProjectSettingsSection = "/Script/EngineSettings.GeneralProjectSettings";
    /// <summary>The key in <see cref="ProjectSettingsSection"/> whose value is the game version.</summary>
    public const string ProjectVersionKey = "ProjectVersion";
    /// <summary>The root that soft object paths of the game's assets start with.</summary>
    public const string SoftPathRoot = "/Game";
    /// <summary>The folder in the archive that <see cref="SoftPathRoot"/> stands for.</summary>
    public const string ContentRoot = "Pal/Content";
    /// <summary>
    /// The folder below <see cref="ContentRoot"/> with a folder for each language but Japanese, which holds the copies
    /// of the tables in that language.
    /// </summary>
    public const string LanguagesFolder = "L10N";
    /// <summary>The value type of a data table column that holds soft object paths.</summary>
    public const string SoftObjectValueType = "SoftObjectProperty";
    /// <summary>The value type of a data table column that holds text.</summary>
    public const string TextValueType = "TextProperty";
    /// <summary>The path of the character table of the pals.</summary>
    public const string MonsterTable = "Pal/Content/Pal/DataTable/Character/DT_PalMonsterParameter.uasset";
    /// <summary>The path of the character table of the humans.</summary>
    public const string HumanTable = "Pal/Content/Pal/DataTable/Character/DT_PalHumanParameter.uasset";

    /// <summary>
    /// Matches the archive paths of the weapon icon textures that the loader saves as PNG files.
    /// </summary>
    [GeneratedRegex(
        @"^Pal/Content/Others/InventoryItemIcon/Texture/T_itemicon_Weapon_"
            + @"(AssaultRifle_Default1|HandGun_Default|PumpActionShotgun|Launcher_Default|Bat|FragGrenade"
            + @"|FlameThrower_Default|GatlingGun|BowGun|LaserRifle"
            + @"|GuidedMissileLauncher|GrenadeLauncher|Katana)\.uasset$",
        RegexOptions.ExplicitCapture)]
    public static partial Regex WeaponIconRegex();
}