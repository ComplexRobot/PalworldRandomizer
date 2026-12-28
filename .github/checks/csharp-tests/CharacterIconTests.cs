using NUnit.Framework;
using PalworldRandomizer.Core.PalworldDefinitions;
using PalworldRandomizer.Core.Randomizer;

namespace CSharpTests;

/// <summary>
/// Tests of the icon that each character gets from the game files, also from those of an update that lacks tables or
/// pictures. icons_archive of made_up_game_files.py tells what the archives hold.
/// </summary>
public sealed class CharacterIconTests : MadeUpGameFileTests {
    /// <summary>The icon of the first pal.</summary>
    private const string _palIcon = "PalIcon/T_MadeUpPal.png";

    /// <summary>The general icon of the pals.</summary>
    private const string _unknownIcon = "PalIcon/T_icon_unknown.png";

    /// <summary>The icon that several humans have in the table of the icons.</summary>
    private const string _humanIcon = "PalIcon/Human/T_MadeUpHuman.png";

    /// <summary>The general icon of the humans.</summary>
    private const string _commonHumanIcon = "PalIcon/Human/T_CommonHuman_icon_normal.png";

    /// <summary>The path of the picture of <see cref="_humanIcon"/> in its row.</summary>
    private const string _humanPicture = "/Game/Pal/Texture/PalIcon/Normal/T_MadeUpHuman.T_MadeUpHuman";

    /// <summary>A pal whose name has additions that the app knows.</summary>
    private const string _raidPal = "RAID_MadeUpPal_2";

    /// <summary>A pal whose name has an addition that the app does not know, and whose species has an icon.</summary>
    private const string _rushPal = "BOSS_MadeUpPal_Rush";

    /// <summary>A pal without an icon.</summary>
    private const string _plainPal = "MadeUpPlainPal";

    /// <summary>A human whose whole name has an icon, but not the name without its number.</summary>
    private const string _numberedHuman = "MadeUpHuman_01";

    /// <summary>A human boss with an icon in both tables.</summary>
    private const string _bossHuman = "BOSS_MadeUpHuman";

    /// <summary>A human boss with an icon in the table of all characters alone.</summary>
    private const string _questHuman = "BOSS_MadeUpHuman_Quest";

    /// <summary>A human with a bat.</summary>
    private const string _fighter = "MadeUpFighter";

    /// <summary>A human with a katana.</summary>
    private const string _swordsman = "MadeUpSwordsman";

    /// <summary>
    /// A character has the icon that the game sets for its whole name, else for the name without its additions, else
    /// for its species. A human without one has the icon of the weapon, and whoever is left the general icon.
    /// </summary>
    [Test]
    public void EachCharacterHasItsIcon() => AssertIcons("archive_icons.pak", []);

    /// <summary>
    /// Without a table of the icons that can be read, only the human boss with an icon in the other table keeps an icon
    /// of its own.
    /// </summary>
    [TestCase("archive_without_icon_table.pak")]
    [TestCase("archive_damaged_icon_table.pak")]
    [TestCase("archive_empty_icon_table.pak")]
    [TestCase(MadeUpGameFiles.IconTableWithoutPathsArchive)]
    public void ABrokenIconTableLeavesTheStandIns(string archive) {
        string? text = AssertIcons(archive, new() {
            [Pal] = _unknownIcon,
            [_raidPal] = _unknownIcon,
            [_rushPal] = _unknownIcon,
            [_numberedHuman] = _commonHumanIcon,
            [_questHuman] = _commonHumanIcon,
        });
        AssertFaults(text, 9, (AssetPaths.CharacterIconTable, 9));
    }

    /// <summary>
    /// A row of the table of the icons that has an empty path, or that lacks the column with the path, costs only those
    /// characters their icon that need the row, and each of them gets the next one. The text names the row.
    /// </summary>
    [TestCase("archive_empty_icon_paths.pak")]
    [TestCase(MadeUpGameFiles.IconRowsWithoutColumnArchive)]
    public void ARowWithoutAPathTouchesOnlyItsCharacters(string archive) {
        string? text = AssertIcons(archive, new() {
            [Pal] = _unknownIcon,
            [_raidPal] = _unknownIcon,
            [_numberedHuman] = _commonHumanIcon,
        });
        AssertFaults(text, 4, ($"{AssetPaths.CharacterIconTable}, row {Pal}", 2),
            ($"{AssetPaths.CharacterIconTable}, row {_rushPal}", 1),
            ($"{AssetPaths.CharacterIconTable}, row {_numberedHuman}", 1));
    }

    /// <summary>
    /// Without the table of the human bosses, a boss gets the icon in the table of all characters.
    /// </summary>
    [Test]
    public void AMissingBossTableLeavesTheOtherTable() {
        string? text = AssertIcons("archive_without_boss_icon_table.pak", new() { [_bossHuman] = _humanIcon });
        AssertFaults(text, 2, (AssetPaths.BossNpcIconTable, 2));
    }

    /// <summary>
    /// A picture that is missing or cannot be read costs only those characters their icon that need it, and each of
    /// them gets the next one.
    /// </summary>
    [Test]
    public void ABrokenPictureTouchesOnlyItsCharacters() {
        const string folder = "Pal/Content/Others/InventoryItemIcon/Texture/";
        string? text = AssertIcons(MadeUpGameFiles.BrokenIconsArchive, new() {
            [_rushPal] = _unknownIcon,
            [_numberedHuman] = _commonHumanIcon,
            [_bossHuman] = _commonHumanIcon,
            [_questHuman] = _commonHumanIcon,
            [_fighter] = _commonHumanIcon,
            [_swordsman] = _commonHumanIcon,
        });
        AssertFaults(text, 6, (_humanPicture, 3),
            ("/Game/Pal/Texture/PalIcon/Normal/T_MadeUpSpecies.T_MadeUpSpecies", 1),
            ("/Game/Pal/Texture/PalIcon/NPC/T_BOSS_MadeUpHuman.T_BOSS_MadeUpHuman", 1),
            ($"{folder}T_itemicon_Weapon_Bat.uasset", 1), ("T_itemicon_Weapon_Katana.png", 1));
    }

    /// <summary>
    /// Without the general icons, the characters that need them have no icon.
    /// </summary>
    [Test]
    public void AMissingGeneralIconLeavesNoIcon() {
        string? text = AssertIcons("archive_without_general_icons.pak",
            new() { [_plainPal] = null, [Human] = null });
        AssertFaults(text, 2, (AssetPaths.UnknownIcon, 1), (AssetPaths.CommonHumanIcon, 1));
    }

    /// <summary>
    /// The text for the error log names ten of many missing pictures, and gives the number of the others.
    /// </summary>
    [Test]
    public void TheTextNamesTenPictures() {
        string[] lines = LoadArchive("archive_missing_pictures.pak").IconFaultText!.Split('\n');
        Assert.That(lines, Has.Length.EqualTo(12));
        Assert.That(lines[0], Does.EndWith("Characters concerned: 12."));
        Assert.That(lines[1..11], Is.All.StartsWith("Characters that need '/Game/MadeUp/MadeUpPal"));
        Assert.That(lines[11], Is.EqualTo("Other tables and pictures: 2."));
    }

    /// <summary>
    /// Loads the archive and asserts that each of its characters has the icon of <paramref name="changes"/>, or else
    /// the one that it has in archive_icons.pak, and that the store of the icons holds it. Null stands for no icon.
    /// Returns the text for the error log, which is there only when the archive gives some character another icon.
    /// </summary>
    private string? AssertIcons(string archive, Dictionary<string, string?> changes) {
        Dictionary<string, string?> icons = new() {
            [Pal] = _palIcon,
            [_raidPal] = _palIcon,
            [_rushPal] = "PalIcon/T_MadeUpSpecies.png",
            [_plainPal] = _unknownIcon,
            [Human] = _commonHumanIcon,
            [_numberedHuman] = _humanIcon,
            [_bossHuman] = "NPC/T_BOSS_MadeUpHuman.png",
            [_questHuman] = _humanIcon,
            [_fighter] = "InventoryItemIcon/T_itemicon_Weapon_Bat.png",
            [_swordsman] = "InventoryItemIcon/T_itemicon_Weapon_Katana.png",
        };

        foreach ((string character, string? icon) in changes) {
            icons[character] = icon;
        }

        Data game = LoadArchive(archive);
        Assert.That(game.PalIcon, Is.EquivalentTo(icons.Where(pair => pair.Value is not null)));
        Assert.That(game.PalIcon.Values.Select(icon => Files.PathOf(Path.Combine("Icons", icon))),
            Is.All.Matches<string>(File.Exists));
        Assert.That(game.IconFaultText is null, Is.EqualTo(changes.Count == 0));
        return game.IconFaultText;
    }

    /// <summary>
    /// Asserts that <paramref name="text"/> gives the number of all characters concerned, and one line for each of
    /// <paramref name="faults"/> with the number of characters that need it, those with the most characters first.
    /// </summary>
    private static void AssertFaults(string? text, int characterCount, params (string Asset, int Count)[] faults) {
        string[] lines = text!.Split('\n');
        Assert.That(lines[0], Does.EndWith($"Characters concerned: {characterCount}."));
        Assert.That(lines[1], Does.StartWith($"Characters that need '{faults[0].Asset}': {faults[0].Count}. "));
        Assert.That(lines[1..].Select(line => line[..(line.IndexOf(". ", StringComparison.Ordinal) + 1)]),
            Is.EquivalentTo(faults.Select(fault => $"Characters that need '{fault.Asset}': {fault.Count}.")));
    }
}