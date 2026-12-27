using System.IO;

namespace PalworldRandomizer.Core.Serializer;

/// <summary>
/// Keeps each icon as a PNG file at its name below <paramref name="folder"/>. Several processes can write the same icon
/// at once, and a file with the name of an icon is always whole. A process that ends during a write leaves its draft
/// behind, which has a name of its own and which nothing reads.
/// </summary>
/// <param name="folder">The folder that holds the icon files.</param>
public sealed class FileIconStore(string folder) : IIconStore {
    /// <summary>
    /// How often a write tries to give a finished draft the name of its icon.
    /// </summary>
    private const int _attemptCount = 100;

    /// <summary>
    /// The time between two of these attempts.
    /// </summary>
    private static readonly TimeSpan _pause = TimeSpan.FromMilliseconds(10);

    /// <inheritdoc/>
    public bool Exists(string name) => File.Exists(FilePath(name));

    /// <inheritdoc/>
    public void Write(string name, byte[] png) {
        string path = FilePath(name);

        try {
            WriteFile(path, png);
        } catch (IOException failure) {
            throw Loss(path, failure);
        } catch (UnauthorizedAccessException failure) {
            throw Loss(path, failure);
        }
    }

    /// <inheritdoc/>
    public Task<byte[]> ReadAsync(string name) {
        string path = FilePath(name);
        return File.Exists(path)
            ? File.ReadAllBytesAsync(path)
            : throw new FileNotFoundException($"The icon store holds no icon '{name}'.", path);
    }

    /// <summary>
    /// Writes <paramref name="png"/> to a draft and gives that the name <paramref name="path"/>.
    /// </summary>
    private static void WriteFile(string path, byte[] png) {
        Directory.CreateDirectory(Path.GetDirectoryName(path)!);
        string draft = $"{path}.{Path.GetRandomFileName()}";

        try {
            File.WriteAllBytes(draft, png);
            PutInPlace(draft, path);
        } finally {
            File.Delete(draft);
        }
    }

    /// <summary>
    /// Deletes the older icon at <paramref name="path"/>, whose new one the system did not take, and returns the
    /// exception for that, which also tells when the older one stays.
    /// </summary>
    private static IOException Loss(string path, Exception failure) {
        bool stays = !TryDelete(path) && File.Exists(path);
        return new($"The app could not save the icon {path}{(stays ? ", and an older one stays there" : "")}: "
            + failure.Message, failure);
    }

    /// <summary>
    /// Deletes the file at <paramref name="path"/>. Returns false when the system refuses it.
    /// </summary>
    private static bool TryDelete(string path) {
        try {
            File.Delete(path);
            return true;
        } catch (IOException) {
            return false;
        } catch (UnauthorizedAccessException) {
            return false;
        }
    }

    /// <summary>
    /// Renames the file <paramref name="draft"/> to <paramref name="path"/> and replaces a file there. Windows refuses
    /// that while another process reads or replaces the same file, so it tries again until its attempts are used up.
    /// </summary>
    private static void PutInPlace(string draft, string path) {
        for (int attempt = 1; !TryMove(draft, path, attempt == _attemptCount); attempt++) {
            Thread.Sleep(_pause);
        }
    }

    /// <summary>
    /// Renames the file <paramref name="draft"/> to <paramref name="path"/>. Returns false when the system refuses it,
    /// and throws its reason instead when <paramref name="isLast"/> is true.
    /// </summary>
    private static bool TryMove(string draft, string path, bool isLast) {
        try {
            File.Move(draft, path, true);
            return true;
        } catch (IOException) when (!isLast) {
            return false;
        } catch (UnauthorizedAccessException) when (!isLast) {
            return false;
        }
    }

    /// <summary>
    /// The path of the file of the icon named <paramref name="name"/>.
    /// </summary>
    private string FilePath(string name) => Path.Combine(folder, name);
}