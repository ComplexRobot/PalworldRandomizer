using System.IO;

namespace PalworldRandomizer.Core.Serializer;

/// <summary>
/// Keeps each icon as a PNG file at its name below <paramref name="folder"/>.
/// </summary>
/// <param name="folder">The folder that holds the icon files.</param>
public sealed class FileIconStore(string folder) : IIconStore {
    /// <inheritdoc/>
    public bool Exists(string name) => File.Exists(FilePath(name));

    /// <inheritdoc/>
    public void Write(string name, byte[] png) {
        string path = FilePath(name);
        Directory.CreateDirectory(Path.GetDirectoryName(path)!);
        File.WriteAllBytes(path, png);
    }

    /// <inheritdoc/>
    public Task<byte[]> ReadAsync(string name) {
        string path = FilePath(name);
        return File.Exists(path)
            ? File.ReadAllBytesAsync(path)
            : throw new FileNotFoundException($"The icon store holds no icon '{name}'.", path);
    }

    /// <summary>
    /// The path of the file of the icon named <paramref name="name"/>.
    /// </summary>
    private string FilePath(string name) => Path.Combine(folder, name);
}