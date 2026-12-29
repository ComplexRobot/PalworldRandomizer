using System.Diagnostics;
using System.Reflection;
using PalworldRandomizer.Core.PalworldDefinitions;

namespace CSharpTests;

/// <summary>
/// The made-up game files that made_up_game_files.py writes, in a temporary folder that goes with this object. FILES of
/// that script says what each file is.
/// </summary>
internal sealed class MadeUpGameFiles : IDisposable {
    /// <summary>The archive that passes the test and the loading.</summary>
    public const string Archive = "archive.pak";

    /// <summary>The mapping file that passes the test and the loading.</summary>
    public const string Mappings = "mappings.usmap";

    /// <summary>The archive of a later version, which <see cref="Mappings"/> does not fit.</summary>
    public const string UpdatedArchive = "archive_updated.pak";

    /// <summary>The archive that lacks its end.</summary>
    public const string CutShortArchive = "archive_cut_short.pak";

    /// <summary>The archive that passes the test but fails the loading, because it has no table of cages.</summary>
    public const string ArchiveWithoutCages = "archive_without_cages.pak";

    /// <summary>The archive that has areas of every kind.</summary>
    public const string AreasArchive = "archive_areas.pak";

    /// <summary>The archive whose pictures of single characters and weapons are missing or cannot be read.</summary>
    public const string BrokenIconsArchive = "archive_broken_icons.pak";

    /// <summary>The archive in whose table of the icons some rows lack the column with the path.</summary>
    public const string IconRowsWithoutColumnArchive = "archive_icon_rows_without_column.pak";

    /// <summary>The archive whose table of the icons has no column with paths.</summary>
    public const string IconTableWithoutPathsArchive = "archive_icon_table_without_paths.pak";

    /// <summary>The archive that has a member for each group of areas and of characters.</summary>
    public const string GroupsArchive = "archive_groups.pak";

    /// <summary>The archive for the choices of single areas and characters.</summary>
    public const string ChoicesArchive = "archive_choices.pak";

    /// <summary>The archive with far more nocturnal Pals than others.</summary>
    public const string NightArchive = "archive_night.pak";

    /// <summary>The archive whose words and symbols for the lists are partly missing or damaged.</summary>
    public const string BrokenListsArchive = "archive_broken_lists.pak";

    /// <summary>The mapping file whose content is damaged.</summary>
    public const string DamagedMappings = "mappings_damaged.usmap";

    /// <summary>The settings file that <see cref="Archive"/> holds compressed, before the compression.</summary>
    public const string Settings = "settings.ini";

    /// <summary>The game version in the archive.</summary>
    public const string GameVersion = "1.2.3.4";

    /// <summary>The game version in the archives of a later version.</summary>
    public const string LaterVersion = "1.2.4.5";

    /// <summary>The file name of the only weapon icon that a loading of <see cref="Archive"/> saves.</summary>
    public const string WeaponIcon = "T_itemicon_Weapon_Bat.png";

    /// <summary>The file name of the symbol for an alpha.</summary>
    public const string AlphaIcon = "T_icon_enemy_strong.png";

    /// <summary>The file name of the symbol for the night.</summary>
    public const string NightIcon = "T_icon_timezone_night.png";

    /// <summary>The file name of the picture of each known element type.</summary>
    public static IReadOnlyList<string> ElementIcons { get; } =
        [.. KnownElementTypes.All.Index().Select(element => $"T_Icon_element_s_0{element.Index}.png")];

    /// <summary>
    /// The file names of the pictures of the known kinds of work suitability, in the order of their numbers, which is
    /// not that of the kinds.
    /// </summary>
    public static IReadOnlyList<string> WorkIcons { get; } =
        [.. KnownWorkKinds.All.Index().Select(kind => $"T_icon_palwork_{kind.Index:00}.png")];

    /// <summary>The folder of the files.</summary>
    private readonly string _folder = Directory.CreateTempSubdirectory().FullName;

    /// <summary>
    /// Writes the files with Python.
    /// </summary>
    public MadeUpGameFiles() {
        string script = typeof(MadeUpGameFiles).Assembly.GetCustomAttributes<AssemblyMetadataAttribute>()
            .Single(item => item.Key == nameof(MadeUpGameFiles)).Value!;
        using var python = Process.Start("python3", ["-B", script, _folder]);
        python.WaitForExit();

        if (python.ExitCode != 0) {
            throw new InvalidOperationException($"{script} exited with {python.ExitCode}.");
        }
    }

    /// <summary>
    /// The path of the file with that name.
    /// </summary>
    public string PathOf(string name) => Path.Combine(_folder, name);

    /// <summary>
    /// The bytes of the file with that name.
    /// </summary>
    public byte[] Bytes(string name) => File.ReadAllBytes(PathOf(name));

    /// <summary>
    /// A stream of the file with that name.
    /// </summary>
    public GameFileStream Open(string name) => new(Bytes(name));

    /// <summary>
    /// Deletes the folder.
    /// </summary>
    public void Dispose() => Directory.Delete(_folder, true);
}