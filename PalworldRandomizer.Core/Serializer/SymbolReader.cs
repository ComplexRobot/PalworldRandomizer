using System.IO;
using CUE4Parse.UE4.Assets.Objects;
using CUE4Parse.UE4.Assets.Objects.Properties;
using CUE4Parse.Utils;
using PalworldRandomizer.Core.PalworldDefinitions;

namespace PalworldRandomizer.Core.Serializer;

/// <summary>
/// Saves the pictures of the game that stand for a fact about a character in the icon store of the
/// <paramref name="files"/>. One that is missing or cannot be read leaves a note in <paramref name="faults"/>. When the
/// system stops giving the archive, <see cref="VfsFileProvider.ReadFailure"/> still ends the loading.
/// </summary>
/// <param name="files">The game files.</param>
/// <param name="faults">Takes what the game files lack.</param>
internal sealed class SymbolReader(VfsFileProvider files, ListFaults faults) {
    /// <summary>
    /// Saves the symbol for an alpha without its empty edges, which would leave little of it at the size of a text.
    /// Returns its name in the icon store, or null when it cannot be read.
    /// </summary>
    public string? SaveAlpha() => Save(AssetPaths.AlphaSymbol, true);

    /// <summary>
    /// Does the same for the symbol for the night.
    /// </summary>
    public string? SaveNight() => Save(AssetPaths.NightSymbol, true);

    /// <summary>
    /// Saves the picture of each of <paramref name="elementTypes"/>, and returns their names in the icon store in the
    /// same order, or null for one without a picture that can be read. That a new type has none is no fault.
    /// </summary>
    public IReadOnlyList<string?> SaveElements(IReadOnlyList<string> elementTypes) =>
        SaveValues(elementTypes, KnownElementTypes.All, AssetPaths.ElementWidget, false);

    /// <summary>
    /// Does the same for each of <paramref name="workKinds"/>, and leaves out the empty edges of their pictures. The
    /// widget of the game has to tell these pictures, because the numbers in the names of their files follow another
    /// order than the kinds.
    /// </summary>
    public IReadOnlyList<string?> SaveWorkKinds(IReadOnlyList<string> workKinds) =>
        SaveValues(workKinds, KnownWorkKinds.All, AssetPaths.WorkWidget, true);

    /// <summary>
    /// Saves the picture that the widget of the game at the path <paramref name="widget"/> has for each of
    /// <paramref name="names"/>, and returns their names in the icon store in the same order, or null for one without a
    /// picture that can be read. Only one of <paramref name="known"/> without a picture in the widget is a fault. With
    /// <paramref name="cutsEdges"/>, the pictures lose their empty edges.
    /// </summary>
    private IReadOnlyList<string?> SaveValues(IReadOnlyList<string> names, IReadOnlyList<string> known,
        string widget, bool cutsEdges) {
        Dictionary<string, string> paths = [];

        if (ContentCheck.FailureOf(() => paths = ReadPicturePaths(widget)) is Exception failure) {
            faults.Add($"The pictures in '{widget}' cannot be read. {failure.Message}");
        } else {
            foreach (string name in names.Intersect(known).Except(paths.Keys)) {
                faults.Add($"'{widget}' has no picture for '{name}'.");
            }
        }

        return [.. names.Select(name => paths.TryGetValue(name, out string? path) ? Save(path, cutsEdges) : null)];
    }

    /// <summary>
    /// The path of each picture in the widget of the game at the path <paramref name="widget"/>, by the name of the
    /// value for which it stands. Throws one of the exceptions of <see cref="ContentCheck"/> when the widget is missing
    /// or cannot be read.
    /// </summary>
    private Dictionary<string, string> ReadPicturePaths(string widget) {
        UScriptMap pictures = files.LoadAsset(widget)
            .Select(export => export.GetOrDefault<UScriptMap?>(PictureWidget.PictureMap)).OfType<UScriptMap>()
            .FirstOrDefault() ?? throw new InvalidDataException($"It has no '{PictureWidget.PictureMap}'.");
        return pictures.Properties
            .Select(pair => pair.Key is EnumProperty name
                && pair.Value is ObjectProperty { Value.ResolvedObject: { } picture }
                ? (Name: StructData.EnumText(name), Path: HardPath(picture.GetPathName()))
                : ((string Name, string Path)?)null)
            .OfType<(string Name, string Path)>()
            .ToDictionary(picture => picture.Name, picture => picture.Path);
    }

    /// <summary>
    /// The path in the archive of the package with the object at <paramref name="path"/>. CUE4Parse gives a soft path
    /// only for an object whose package it does not find.
    /// </summary>
    private static string HardPath(string path) =>
        path.StartsWith(GameArchive.SoftPathRoot, StringComparison.Ordinal)
            ? VfsFileProvider.SoftPathToHardPath(path)
            : $"{path.SubstringBeforeLast('.')}{UnrealNames.PackageExtension}";

    /// <summary>
    /// Saves the picture at <paramref name="path"/> and returns its name, or null when it cannot be read.
    /// </summary>
    private string? Save(string path, bool cutsEdges) {
        string? icon = null;

        if (ContentCheck.FailureOf(() => icon = files.SaveTexturePng(path, UAssetData.SymbolPath(),
            files.GameVersionUpdated, cutsEdges)) is Exception failure) {
            faults.Add($"The picture '{path}' cannot be read. {failure.Message}");
        }

        return icon;
    }
}