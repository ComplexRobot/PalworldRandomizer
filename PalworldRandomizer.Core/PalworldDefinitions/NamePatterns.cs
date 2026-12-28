using System.Text.RegularExpressions;

namespace PalworldRandomizer.Core.PalworldDefinitions;

/// <summary>
/// Regular expressions over the game's character names and asset paths.
/// </summary>
public static partial class NamePatterns {
    /// <summary>
    /// Matches a character key. The <c>name</c> group holds the key without a <c>Quest_</c> prefix and without a
    /// numeric, <c>_Flower</c>, <c>_MAX</c> or <c>_Oilrig</c> suffix. The icon table lookup uses that key, without
    /// the part up to and including its first <c>_</c> for a boss or summon pal.
    /// </summary>
    [GeneratedRegex("^(Quest(_[^_]+)?_)?(?<name>.+?)(_[0-9]+(_.+)?|_Flower|_MAX|_Oilrig)?$",
        RegexOptions.IgnoreCase | RegexOptions.ExplicitCapture)]
    public static partial Regex ResourceKeyRegex();

    /// <summary>Matches the asset path of an egg spawner (<c>bp_palmapobjectspawner_palegg_*.uasset</c>).</summary>
    [GeneratedRegex(@"^Pal/Content/Pal/Blueprint/MapObject/Spawner/bp_palmapobjectspawner_palegg_.+?\.uasset$")]
    public static partial Regex EggSpawnerRegex();

    /// <summary>
    /// Matches the character names of the flying species, with an optional prefix and an optional suffix of one
    /// <c>_</c> part.
    /// </summary>
    [GeneratedRegex("^(.+?_)?(HawkBird|Eagle|BirdDragon|ThunderBird|RedArmorBird|HadesBird|Suzaku|Horus|"
        + "YakushimaMonster002|YakushimaMonster003|YakushimaBoss001|GhostDragon|BlueSkyDragon)(_[^_]+)?$",
        RegexOptions.IgnoreCase | RegexOptions.ExplicitCapture)]
    public static partial Regex FlyingPalNameRegex();

    /// <summary>
    /// Matches a character name. The <c>prefix</c> group holds a <c>RAID_</c>, <c>PREDATOR_</c>, <c>SUMMON_</c> or
    /// <c>Quest_</c> prefix and the <c>suffix</c> group a variant suffix such as a number, <c>MAX</c>,
    /// <c>Oilrig</c>, <c>Otomo</c> or <c>Tower</c>.
    /// </summary>
    [GeneratedRegex(
        "^(?<prefix>(RAID|PREDATOR|SUMMON|Quest(_[^_]+)?)_)?"
            + ".+?"
            + "(_(?<suffix>([0-9]+(_.+)?|MAX|Oilrig|Otomo|Hand_(Left|Right)"
            + "|Head|Tower|Quest(_(Friend|Enemy))?|BossRush)(_[0-9]+)?))?$",
        RegexOptions.IgnoreCase | RegexOptions.ExplicitCapture)]
    public static partial Regex NameSuffixRegex();

    /// <summary>
    /// Matches a character name. Group 3 holds the name without a <c>BOSS_</c>, <c>GYM_</c>, <c>RAID_</c>,
    /// <c>PREDATOR_</c> or <c>SUMMON_</c> prefix and without a numeric, <c>_MAX</c> or <c>_Oilrig</c> suffix.
    /// </summary>
    [GeneratedRegex("^((BOSS|GYM|RAID|PREDATOR|SUMMON)_)?(.+?)(_([0-9]+(_.+)?|MAX|Oilrig))?$", RegexOptions.IgnoreCase)]
    public static partial Regex BaseNameRegex();

    /// <summary>
    /// Matches a text that a table of the game holds in place of a name or a word: <c>-</c>, <c>Unidentified Pal</c>,
    /// or the code of a language and <c>text</c> after a <c>_</c> or a space, such as <c>en_text</c>,
    /// <c>pt-BR_Text</c>, <c>zh_Hans_Text</c> and <c>zh-hans text</c>.
    /// </summary>
    [GeneratedRegex("^(-|Unidentified Pal|[a-z]{2}([-_][a-z]+)?[_ ]text)$",
        RegexOptions.IgnoreCase | RegexOptions.ExplicitCapture)]
    public static partial Regex PlaceholderRegex();

    /// <summary>
    /// Matches a species name and splits it into an optional <c>Quest_</c> or <c>Quest_X_</c> prefix (group
    /// <c>prefix</c>) and the rest (group <c>name</c>). Case-insensitive.
    /// </summary>
    [GeneratedRegex("^(?<prefix>Quest(_[^_]+)?_)?(?<name>.+)$", RegexOptions.IgnoreCase | RegexOptions.ExplicitCapture)]
    public static partial Regex QuestNameRegex();

    /// <summary>
    /// Matches a PalSchema blueprint key: a class name ending in "_C", optionally preceded by a "/Game/Pal/Blueprint/"
    /// path and package. Captures the groups "folder", "package" and "class", the class name without its "_C" suffix.
    /// </summary>
    [GeneratedRegex("^(/Game/Pal/Blueprint/(?<folder>.+?)/(?<package>[^./]+)\\.)?(?<class>[^./]+?)_C$",
        RegexOptions.ExplicitCapture)]
    public static partial Regex SchemaPathRegex();
}