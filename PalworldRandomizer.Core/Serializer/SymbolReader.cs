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
    /// Saves the picture of each of <see cref="ElementType.All"/>, and returns their names in the icon store in the
    /// same order, or null for one that cannot be read.
    /// </summary>
    public IReadOnlyList<string?> SaveElements() =>
        [.. ElementType.All.Select(element => Save(element.PicturePath, false))];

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