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
    /// Saves the picture of each of <paramref name="elementTypes"/>, and returns their names in the icon store in the
    /// same order, or null for one without a picture that can be read. That a new type has none is no fault.
    /// </summary>
    public IReadOnlyList<string?> SaveElements(IReadOnlyList<string> elementTypes) {
        Dictionary<string, string> paths = [];

        if (ContentCheck.FailureOf(() => paths = ReadElementPaths()) is Exception failure) {
            faults.Add($"The pictures of the element types in '{AssetPaths.ElementWidget}' cannot be read. "
                + failure.Message);
        } else {
            foreach (string name in elementTypes.Intersect(KnownElementTypes.All).Except(paths.Keys)) {
                faults.Add($"'{AssetPaths.ElementWidget}' has no picture for the element type '{name}'.");
            }
        }

        return [.. elementTypes.Select(name => paths.TryGetValue(name, out string? path) ? Save(path, false) : null)];
    }

    /// <summary>
    /// The path of the picture of each element type for which the widget of the game has one, by the name of the type.
    /// Throws one of the exceptions of <see cref="ContentCheck"/> when the widget is missing or cannot be read.
    /// </summary>
    private Dictionary<string, string> ReadElementPaths() {
        UScriptMap pictures = files.LoadAsset(AssetPaths.ElementWidget)
            .Select(export => export.GetOrDefault<UScriptMap?>(ElementEnum.PictureMap)).OfType<UScriptMap>()
            .FirstOrDefault() ?? throw new InvalidDataException($"It has no '{ElementEnum.PictureMap}'.");
        Dictionary<string, string> paths = [];

        foreach ((FPropertyTagType key, FPropertyTagType? value) in pictures.Properties) {
            if (key is EnumProperty type && value is ObjectProperty { Value.ResolvedObject: { } picture }) {
                paths[type.Value.Text.SubstringAfterLast(':')] = HardPath(picture.GetPathName());
            }
        }

        return paths;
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