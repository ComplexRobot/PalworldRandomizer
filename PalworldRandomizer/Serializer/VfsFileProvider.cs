using System.IO;
using CUE4Parse.FileProvider.Objects;
using CUE4Parse.FileProvider.Vfs;
using CUE4Parse.UE4.Assets;
using CUE4Parse.UE4.Assets.Exports;
using CUE4Parse.UE4.Assets.Exports.Engine;
using CUE4Parse.UE4.Assets.Exports.Texture;
using CUE4Parse.UE4.Assets.Objects;
using CUE4Parse.UE4.Assets.Objects.Properties;
using CUE4Parse.UE4.Objects.UObject;
using CUE4Parse.UE4.Versions;
using CUE4Parse_Conversion.Options;
using CUE4Parse_Conversion.Textures;

namespace PalworldRandomizer.Serializer;

/// <summary>
/// File provider for the game's UE 5.1 archives and for loose files on disk, with case-insensitive paths. Texture
/// files it saves as PNG are written in the background; <see cref="DisposeAsync"/> waits for those writes.
/// </summary>
public class VfsFileProvider()
    : AbstractVfsFileProvider(new VersionContainer(EGame.GAME_UE5_1), StringComparer.OrdinalIgnoreCase),
    IAsyncDisposable {
    /// <summary><see langword="true"/> if a game version change was detected during initial load.</summary>
    public bool GameVersionUpdated { get; set; } = false;

    /// <summary>
    /// PNG paths <see cref="SaveTexturePng"/> has already handled, so each file is saved at most once.
    /// </summary>
    private readonly HashSet<string> _savedImagePaths = [];
    /// <summary>
    /// PNG writes started by <see cref="SaveTexturePng"/>. <see cref="DisposeAsync"/> waits for them.
    /// </summary>
    private readonly List<Task> _fileSaveTasks = [];
    /// <summary>
    /// Options <see cref="SaveTexturePng"/> decodes and encodes textures with. They select PNG and write HDR
    /// textures as PNG too.
    /// </summary>
    private static readonly ExportOptions _pngExportOptions = new(exportHdrTexturesAsHdr: false);

    /// <summary>
    /// Does nothing: implements the abstract base method with an empty body.
    /// </summary>
    public override void Initialize() { }

    /// <summary>
    /// Adds a file on disk to the provider's files, under <paramref name="mountPoint"/>.
    /// </summary>
    public void AddFile(string file, string mountPoint) {
        OsGameFile gameFile = new(new(Path.GetDirectoryName(file)!), new(file), mountPoint,
            new VersionContainer(EGame.GAME_UE5_1));
        Files.AddFiles(new Dictionary<string, GameFile> { { gameFile.Path, gameFile } });
    }

    /// <summary>
    /// Changes a soft resource path into a hard path.<br/>
    /// I.e., '/Game/...' -> 'Pal/Content/...uasset'
    /// </summary>
    public static string SoftPathToHardPath(string path) =>
        $"Pal/Content{path["/Game".Length..path.LastIndexOf('.')]}.uasset";

    /// <summary>
    /// Save a uasset file containing texture data to the user's disk as a .png.
    /// </summary>
    /// <param name="path">Path to the uasset data.</param>
    /// <param name="saveFolder">Folder on the disk to save the file.</param>
    /// <param name="forceOverwrite">
    /// If <see langword="true"/>, force the file to be overwritten instead of skipping it when it already exists.
    /// </param>
    /// <returns>The path of the saved .png file.</returns>
    public string SaveTexturePng(string path, string saveFolder, bool forceOverwrite) {
        var gameFile = this[path];

        string filename = saveFolder + '\\' + gameFile.NameWithoutExtension + ".png";

        // Prevent saving the same file multiple times
        if (!_savedImagePaths.Add(filename)) {
            return filename;
        }

        if ((forceOverwrite || !File.Exists(filename)) && TryLoadPackage(gameFile, out var package)) {
            foreach (var export in package.GetExports()) {
                if (export is UTexture texture) {
                    _fileSaveTasks.Add(Task.Run(() =>
                        File.WriteAllBytes(filename,
                            [.. texture.Decode(_pngExportOptions)!.Encode(_pngExportOptions, out _)])));
                    return filename;
                }
            }

            throw new Exception($"'{path}' does not contain texture data.");
        }

        return filename;
    }

    /// <summary>
    /// Waits for any pending asynchronous file save tasks to complete.
    /// </summary>
    public async ValueTask DisposeAsync() => await Task.WhenAll(_fileSaveTasks);

    /// <summary>
    /// Loads the package at <paramref name="path"/> and returns its exports. Throws when the package cannot be loaded.
    /// </summary>
    public IEnumerable<UObject> LoadAsset(string path) {
        if (TryLoadPackage(path, out IPackage? package)) {
            return package.GetExports();
        }

        throw new Exception($"Failed to load package '{path}'.");
    }

    /// <summary>
    /// Returns the rows of the data table at <paramref name="path"/>, keyed by row name. Throws when the asset's first
    /// export is not a data table.
    /// </summary>
    public Dictionary<FName, FStructFallback> LoadDataTable(string path) {
        if (LoadAsset(path).First() is UDataTable dataTable) {
            return dataTable.RowMap;
        }

        throw new Exception($"'{path}' is not a data table.");
    }

    /// <summary>
    /// Loads a data table asset containing SoftObject data.<br/>
    /// i.e., name to asset path mappings.
    /// </summary>
    public Dictionary<string, string?> LoadDataTableSoftObject(string path) {
        if (LoadAsset(path).First() is not UDataTable dataTable) {
            throw new Exception($"'{path}' is not a data table.");
        }

        if (!dataTable.RowMap.First().Value.Properties.Exists(x => x.PropertyType.Text == "SoftObjectProperty")) {
            throw new Exception($"'{path}' is not a SoftObject data table.");
        }

        return dataTable.RowMap.ToDictionary(kvp => kvp.Key.Text,
            kvp => NoneCheck(((SoftObjectProperty)kvp.Value.Properties
                .First(x => x.PropertyType.Text == "SoftObjectProperty")
                .Tag!).Value.AssetPathName),
            StringComparer.OrdinalIgnoreCase);

        static string? NoneCheck(FName fName) => fName.IsNone ? null : fName.Text;
    }

    /// <summary>
    /// Loads a data table asset containing text data.
    /// </summary>
    public Dictionary<string, string?> LoadDataTableText(string path) {
        if (LoadAsset(path).First() is not UDataTable dataTable) {
            throw new Exception($"'{path}' is not a data table.");
        }

        if (dataTable.RowMap.First().Value.Properties[0].PropertyType.Text != "TextProperty") {
            throw new Exception($"'{path}' is not a Text data table.");
        }

        return dataTable.RowMap.ToDictionary(kvp => kvp.Key.Text,
            kvp => ((TextProperty)kvp.Value.Properties[0].Tag!).Value?.Text,
            StringComparer.OrdinalIgnoreCase);
    }

    /// <summary>
    /// Returns the full path on disk of a file added with <see cref="AddFile"/>. Throws when the file at
    /// <paramref name="path"/> is not a file on disk.
    /// </summary>
    public string GetOsFileName(string path) {
        if (this[path] is OsGameFile gameFile) {
            return gameFile.ActualFile.FullName;
        }

        throw new Exception($"'{path}' is not located in the user's file system.");
    }
}