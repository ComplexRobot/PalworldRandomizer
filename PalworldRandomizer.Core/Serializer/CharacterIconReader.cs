using System.IO;
using PalworldRandomizer.Core.PalworldDefinitions;

namespace PalworldRandomizer.Core.Serializer;

/// <summary>
/// Finds the icon of each character in the game files and saves it in the icon store. A table or a picture that is
/// missing or cannot be read costs only those characters their icon that need it. They get the next one that the
/// methods name, and <see cref="Faults"/> counts them.
/// </summary>
internal sealed class CharacterIconReader {
    /// <summary>The folder of the icons of the humans below that of the pals.</summary>
    private const string _humanFolder = "Human";

    /// <summary>The game files, which also save the pictures.</summary>
    private readonly VfsFileProvider _files;

    /// <summary>The table of the icons of all characters.</summary>
    private readonly IconTable _characterIcons;

    /// <summary>The table of the icons of the human bosses.</summary>
    private readonly IconTable _bossNpcIcons;

    /// <summary>The path of each weapon icon that the game files hold, by the name of its PNG file.</summary>
    private readonly Dictionary<string, string> _weaponIcons;

    /// <summary>What the game files lack for the icons, or hold in a form that the app cannot read.</summary>
    public IconFaults Faults { get; } = new();

    /// <summary>
    /// Reads the tables of the icons from <paramref name="files"/>, and saves the icons that stand in for a missing
    /// one: the unknown icon, the common human icon and those of the weapons.
    /// </summary>
    public CharacterIconReader(VfsFileProvider files) {
        _files = files;
        _characterIcons = ReadTable(AssetPaths.CharacterIconTable);
        _bossNpcIcons = ReadTable(AssetPaths.BossNpcIconTable);
        _weaponIcons = files.Files.Keys.Where(path => GameArchive.WeaponIconRegex().IsMatch(path))
            .ToDictionary(path => $"{Path.GetFileNameWithoutExtension(path)}{PngFile.Extension}");
        Save(AssetPaths.UnknownIcon, UAssetData.PalIconPath());
        Save(AssetPaths.CommonHumanIcon, UAssetData.PalIconPath(_humanFolder));

        foreach (string path in _weaponIcons.Values) {
            Save(path, UAssetData.WeaponIconPath());
        }
    }

    /// <summary>
    /// Saves the icon of the pal with the internal name <paramref name="key"/> and returns its name in the icon store.
    /// It is the one that the icon table has for the key, else for the key without its additions, else for the species
    /// in <see cref="CharacterData.Tribe"/>, else the unknown icon. Returns null when that cannot be read either.
    /// </summary>
    /// <param name="key">The internal name.</param>
    /// <param name="pal">The row of the pal.</param>
    /// <param name="hasPrefix">Whether the part of the key up to its first <c>_</c> is an addition.</param>
    public string? PalIcon(string key, CharacterData pal, bool hasPrefix) {
        string baseKey = WithoutAdditions(key);
        string folder = UAssetData.PalIconPath();
        return FromCharacterIcons(key, folder, key, hasPrefix ? baseKey[(baseKey.IndexOf('_') + 1)..] : baseKey,
                pal.Tribe)
            ?? Picture(key, AssetPaths.UnknownIcon, folder);
    }

    /// <summary>
    /// Saves the icon of the human with the internal name <paramref name="key"/> and returns its name in the icon
    /// store. It is the one that the boss NPC icon table has for a boss, else the one that the icon table has for the
    /// key, else for the key without its additions, else the icon of the human's weapon, else the common human icon.
    /// Returns null when that cannot be read either.
    /// </summary>
    /// <param name="key">The internal name.</param>
    /// <param name="human">The row of the human.</param>
    /// <param name="isBoss">Whether the human is a boss.</param>
    public string? HumanIcon(string key, CharacterData human, bool isBoss) {
        string folder = UAssetData.PalIconPath(_humanFolder);
        return (isBoss ? FromTable(_bossNpcIcons, key, key, UAssetData.NpcIconPath()) : null)
            ?? FromCharacterIcons(key, folder, key, WithoutAdditions(key))
            ?? WeaponIcon(key, human)
            ?? Picture(key, AssetPaths.CommonHumanIcon, folder);
    }

    /// <summary>
    /// The <paramref name="key"/> without the additions that <see cref="NamePatterns.ResourceKeyRegex"/> names.
    /// </summary>
    private static string WithoutAdditions(string key) =>
        NamePatterns.ResourceKeyRegex().Match(key).Groups["name"].Value;

    /// <summary>
    /// Saves the first icon that the icon table has for one of <paramref name="rowNames"/>, in their order, and returns
    /// its name, or null when none of them has one.
    /// </summary>
    private string? FromCharacterIcons(string character, string folder, params IEnumerable<string?> rowNames) =>
        rowNames.OfType<string>().Select(rowName => FromTable(_characterIcons, character, rowName, folder))
            .FirstOrDefault(icon => icon is not null);

    /// <summary>
    /// Saves the icon in the row <paramref name="rowName"/> of <paramref name="table"/> and returns its name, or null
    /// when the table has none there or cannot be read. Counts the character for a row without a path.
    /// </summary>
    private string? FromTable(IconTable table, string character, string rowName, string folder) {
        if (Faults.Has(table.Path)) {
            Faults.Count(table.Path, character);
            return null;
        }

        if (!table.Icons.TryGetValue(rowName, out string? icon) || icon == AssetPaths.DummyIcon) {
            return null;
        }

        if (icon is not null) {
            return Picture(character, icon, folder);
        }

        string row = $"{table.Path}, row {rowName}";

        if (!Faults.Has(row)) {
            Faults.Add(row, "The row has no path.");
        }

        Faults.Count(row, character);
        return null;
    }

    /// <summary>
    /// Returns the name of the icon that <see cref="AssetPaths.WeaponIcons"/> has for the weapon of
    /// <paramref name="human"/>, or null when it has none or the picture is missing.
    /// </summary>
    private string? WeaponIcon(string character, CharacterData human) =>
        human.Weapon is string weapon && AssetPaths.WeaponIcons.TryGetValue(weapon, out string? name)
            ? Picture(character, _weaponIcons.GetValueOrDefault(name, name), UAssetData.WeaponIconPath())
            : null;

    /// <summary>
    /// Saves the picture at <paramref name="path"/> for <paramref name="character"/> and returns its name in the icon
    /// store. Returns null when it cannot be read, and counts the character for that.
    /// </summary>
    private string? Picture(string character, string path, string folder) {
        string? icon = Save(path, folder);

        if (icon is null) {
            Faults.Count(path, character);
        }

        return icon;
    }

    /// <summary>
    /// Saves the picture at <paramref name="path"/>, a soft object path or one in the archive, and returns its name in
    /// the icon store. Returns null when it cannot be read.
    /// </summary>
    private string? Save(string path, string folder) {
        string? icon = null;

        if (!Faults.Has(path)) {
            Read(path, () => icon = _files.SaveTexturePng(
                path.StartsWith('/') ? VfsFileProvider.SoftPathToHardPath(path) : path, folder,
                _files.GameVersionUpdated));
        }

        return icon;
    }

    /// <summary>
    /// Reads the table at <paramref name="path"/>, which is empty when it cannot be read.
    /// </summary>
    private IconTable ReadTable(string path) {
        Dictionary<string, string?> icons = [];
        Read(path, () => icons = _files.LoadDataTableSoftObject(path));
        return new(path, icons);
    }

    /// <summary>
    /// Runs <paramref name="read"/> and notes a failure as the fault of <paramref name="path"/>. When the system stops
    /// giving the archive, <see cref="VfsFileProvider.ReadFailure"/> still ends the loading.
    /// </summary>
    private void Read(string path, Action read) {
        if (ContentCheck.FailureOf(read) is Exception failure) {
            Faults.Add(path, failure.Message);
        }
    }

    /// <summary>
    /// A table of the game with an icon in each row.
    /// </summary>
    /// <param name="Path">The path of the table in the archive.</param>
    /// <param name="Icons">The soft object path of each icon by the name of its row, with case ignored.</param>
    private sealed record IconTable(string Path, IReadOnlyDictionary<string, string?> Icons);
}