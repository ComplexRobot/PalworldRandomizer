using System.IO;
using System.Text;
using CUE4Parse;
using CUE4Parse.FileProvider.Objects;
using CUE4Parse.FileProvider.Vfs;
using CUE4Parse.UE4.Assets;
using CUE4Parse.UE4.Assets.Exports;
using CUE4Parse.UE4.Assets.Exports.Engine;
using CUE4Parse.UE4.Assets.Exports.Texture;
using CUE4Parse.UE4.Assets.Objects;
using CUE4Parse.UE4.Assets.Objects.Properties;
using CUE4Parse.UE4.Exceptions;
using CUE4Parse.UE4.Objects.UObject;
using CUE4Parse.UE4.Versions;
using IniParser.Model;
using IniParser.Parser;
using PalworldRandomizer.Core.PalworldDefinitions;

namespace PalworldRandomizer.Core.Serializer;

/// <summary>
/// File provider for the game's archive and for loose files on disk, with case-insensitive paths. Texture files it
/// saves as PNG go to <paramref name="icons"/>.
/// </summary>
/// <param name="icons">The store that the PNG files of the textures go to.</param>
public class VfsFileProvider(IIconStore icons)
    : AbstractVfsFileProvider(new VersionContainer(GameArchive.EngineVersion), StringComparer.OrdinalIgnoreCase) {
    /// <summary>
    /// <see langword="true"/> when <see cref="ReadGameVersion"/> found a version other than the saved one.
    /// </summary>
    public bool GameVersionUpdated { get; private set; }

    /// <summary>
    /// The project version in the archive's DefaultGame.ini, or null until <see cref="ReadGameVersion"/> has read it.
    /// </summary>
    public string? GameVersion { get; private set; }

    /// <summary>
    /// The first failure of the system to give bytes of the archive, or null.
    /// </summary>
    public IOException? ReadFailure => _archive?.ReadFailure;

    /// <summary>
    /// The first failure of the icon store to save an icon, or null.
    /// </summary>
    public IOException? IconFailure { get; private set; }

    /// <summary>
    /// The archive that <see cref="MountArchive"/> took, or null.
    /// </summary>
    private StreamArchive? _archive;

    /// <summary>
    /// Icon names <see cref="SaveTexturePng"/> has already handled, so each icon is saved at most once.
    /// </summary>
    private readonly HashSet<string> _savedImagePaths = [];

    /// <summary>
    /// Does nothing: implements the abstract base method with an empty body.
    /// </summary>
    public override void Initialize() { }

    /// <summary>
    /// Mounts <paramref name="archive"/> as the game's archive and keeps it until the provider is disposed, also when
    /// it throws. Throws <see cref="InvalidDataException"/> when the archive holds nothing that can be mounted.
    /// </summary>
    public void MountArchive(StreamArchive archive) {
        _archive = archive;
        RegisterVfs(GameArchive.ArchiveName, [archive]);

        if (Mount() == 0) {
            throw new InvalidDataException("The archive holds nothing that can be mounted.");
        }
    }

    /// <summary>
    /// Disposes the provider and the archive. CUE4Parse leaves an archive open whose footer it could not read.
    /// </summary>
    public override void Dispose() {
        base.Dispose();
        _archive?.Dispose();
    }

    /// <summary>
    /// Adds a file on disk to the provider's files, under <paramref name="mountPoint"/>.
    /// </summary>
    public void AddFile(string file, string mountPoint) {
        OsGameFile gameFile = new(new(Path.GetDirectoryName(file)!), new(file), mountPoint,
            new VersionContainer(GameArchive.EngineVersion));
        Files.AddFiles(new Dictionary<string, GameFile> { { gameFile.Path, gameFile } });
    }

    /// <summary>
    /// Changes a soft resource path into a hard path.<br/>
    /// I.e., '/Game/...' -> 'Pal/Content/...uasset'
    /// </summary>
    public static string SoftPathToHardPath(string path) =>
        $"{GameArchive.ContentRoot}{path[GameArchive.SoftPathRoot.Length..path.LastIndexOf('.')]}"
            + UnrealNames.PackageExtension;

    /// <summary>
    /// Reads the project version in the archive's DefaultGame.ini into <see cref="GameVersion"/> and sets
    /// <see cref="GameVersionUpdated"/> when it differs from <paramref name="savedGameVersion"/>. Throws
    /// <see cref="InvalidDataException"/> when the archive lacks the ini file, its section or its key.
    /// </summary>
    /// <param name="savedGameVersion">The game version saved by the last run.</param>
    public void ReadGameVersion(string savedGameVersion) {
        if (!TrySaveAsset(GameArchive.ConfigPath, out byte[]? gameIni)) {
            throw new InvalidDataException($"The archive has no '{GameArchive.ConfigPath}'.");
        }

        IniData iniData = new IniDataParser(new() { AllowDuplicateKeys = true })
            .Parse(Encoding.ASCII.GetString(gameIni));
        KeyDataCollection section = iniData[GameArchive.ProjectSettingsSection]
            ?? throw new InvalidDataException(
                $"'{GameArchive.ConfigPath}' has no section '{GameArchive.ProjectSettingsSection}'.");
        GameVersion = section[GameArchive.ProjectVersionKey]
            ?? throw new InvalidDataException(
                $"'{GameArchive.ConfigPath}' has no key '{GameArchive.ProjectVersionKey}'.");
        GameVersionUpdated = GameVersion != savedGameVersion;
    }

    /// <summary>
    /// Saves a uasset file containing texture data as a PNG file in the icon store, on the calling thread. An icon the
    /// store holds is skipped unless <paramref name="forceOverwrite"/> is set. One that the store cannot save is left
    /// out, and <see cref="IconFailure"/> tells why. Throws <see cref="InvalidDataException"/> when the package cannot
    /// be loaded or holds no texture.
    /// </summary>
    /// <param name="path">Path to the uasset data.</param>
    /// <param name="saveFolder">Folder below the images folder that the icon goes to.</param>
    /// <param name="forceOverwrite">
    /// If <see langword="true"/>, force the icon to be overwritten instead of skipping it when it already exists.
    /// </param>
    /// <param name="cutsEdges">Whether the icon lacks the edges in which the texture shows nothing.</param>
    /// <returns>The name of the icon in the icon store.</returns>
    public string SaveTexturePng(string path, string saveFolder, bool forceOverwrite, bool cutsEdges = false) {
        string name = Path.Combine(saveFolder, this[path].NameWithoutExtension + PngFile.Extension);

        if (_savedImagePaths.Add(name) && (forceOverwrite || !icons.Exists(name))) {
            UTexture texture = LoadAsset(path).OfType<UTexture>().FirstOrDefault()
                ?? throw new InvalidDataException($"'{path}' does not contain texture data.");
            WriteIcon(name, cutsEdges ? TexturePng.EncodeVisible(texture) : TexturePng.Encode(texture));
        }

        return name;
    }

    /// <summary>
    /// Saves <paramref name="png"/> in the icon store, and keeps the first failure of the store.
    /// </summary>
    private void WriteIcon(string name, byte[] png) {
        try {
            icons.Write(name, png);
        } catch (IOException failure) {
            IconFailure ??= failure;
        }
    }

    /// <summary>
    /// Has CUE4Parse throw at an error in an export. It otherwise drops the error and keeps what it read before, such
    /// as the first rows of a table. The switch is static and stays on, so no thread can turn it off while another one
    /// reads.
    /// </summary>
    internal static void ReportDamagedContent() => Globals.FatalObjectSerializationErrors = true;

    /// <summary>
    /// Loads the package at <paramref name="path"/> and returns its exports, each of which CUE4Parse reads when the
    /// caller takes it. Throws <see cref="InvalidDataException"/> when the package cannot be loaded. An export whose
    /// content cannot be read throws a <see cref="ParserException"/> when the caller takes it.
    /// </summary>
    public IEnumerable<UObject> LoadAsset(string path) {
        ReportDamagedContent();

        if (TryLoadPackage(path, out IPackage? package)) {
            return package.GetExports();
        }

        throw new InvalidDataException($"Failed to load package '{path}'.", ReadFailure);
    }

    /// <summary>
    /// Returns the rows of the data table at <paramref name="path"/>, keyed by row name. Throws
    /// <see cref="InvalidDataException"/> when the asset has no first export, when that export is not a data table and
    /// when CUE4Parse did not get as far as its rows.
    /// </summary>
    public Dictionary<FName, FStructFallback> LoadDataTable(string path) {
        if (LoadAsset(path).FirstOrDefault() is UDataTable { RowMap: not null } dataTable) {
            return dataTable.RowMap;
        }

        throw new InvalidDataException($"'{path}' is not a data table with rows that can be read.");
    }

    /// <summary>
    /// Loads a data table asset containing SoftObject data.<br/>
    /// i.e., name to asset path mappings. A row without a path has null. Throws <see cref="InvalidDataException"/> when
    /// no row has a column of that type.
    /// </summary>
    public Dictionary<string, string?> LoadDataTableSoftObject(string path) {
        Dictionary<FName, FStructFallback> rows = LoadDataTable(path);

        if (!rows.Values.Any(row => PathIn(row) is not null)) {
            throw new InvalidDataException($"'{path}' is not a SoftObject data table.");
        }

        return rows.ToDictionary(kvp => kvp.Key.Text,
            kvp => PathIn(kvp.Value) is { IsNone: false } name ? name.Text : null,
            StringComparer.OrdinalIgnoreCase);

        static FName? PathIn(FStructFallback row) => ((SoftObjectProperty?)row.Properties
            .Find(x => x.PropertyType.Text == GameArchive.SoftObjectValueType)?.Tag)?.Value.AssetPathName;
    }

    /// <summary>
    /// Loads a data table asset containing text data. Throws <see cref="InvalidDataException"/> when the first column
    /// of the first row holds no text and when the table has no rows.
    /// </summary>
    public Dictionary<string, string?> LoadDataTableText(string path) {
        Dictionary<FName, FStructFallback> rows = LoadDataTable(path);

        if (rows.Values.FirstOrDefault()?.Properties is not [{ PropertyType.Text: GameArchive.TextValueType }, ..]) {
            throw new InvalidDataException($"'{path}' is not a Text data table.");
        }

        return rows.ToDictionary(kvp => kvp.Key.Text,
            kvp => ((TextProperty)kvp.Value.Properties[0].Tag!).Value?.Text,
            StringComparer.OrdinalIgnoreCase);
    }

    /// <summary>
    /// Returns the full path on disk of a file added with <see cref="AddFile"/>. Throws when the file at
    /// <paramref name="path"/> is not a file on disk.
    /// </summary>
    public string GetOSFileName(string path) {
        if (this[path] is OsGameFile gameFile) {
            return gameFile.ActualFile.FullName;
        }

        throw new Exception($"'{path}' is not located in the user's file system.");
    }
}