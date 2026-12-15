namespace PalworldRandomizer.Presentation.Storage;

/// <summary>
/// Keeps the icon PNG files of the game, which a UI hands in. A name is the path of an icon below the images folder,
/// built with <see cref="System.IO.Path.Combine(string, string)"/>.
/// </summary>
public interface IIconStore {
    /// <summary>
    /// True when the store holds an icon named <paramref name="name"/>. Blocks, so it belongs on a background thread.
    /// </summary>
    bool Exists(string name);

    /// <summary>
    /// Stores <paramref name="png"/> as the icon named <paramref name="name"/>, replacing any icon of that name.
    /// Blocks, so it belongs on a background thread.
    /// </summary>
    void Write(string name, byte[] png);

    /// <summary>
    /// Returns the bytes of the icon named <paramref name="name"/>. Throws
    /// <see cref="System.IO.FileNotFoundException"/> when the store holds no icon of that name.
    /// </summary>
    Task<byte[]> ReadAsync(string name);
}