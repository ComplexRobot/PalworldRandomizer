using OffiUtils;
using PalworldRandomizer.Core.Randomizer;

namespace PalworldRandomizer.Core.Serializer;

/// <summary>
/// Opens the two game files the user gives, the archive and the mapping file, and loads the game data from them. Both
/// methods block for seconds to minutes, so a caller runs them on a background thread.
/// </summary>
public interface IGameFileLoader {
    /// <summary>
    /// Checks both files, whatever the other one gave, and returns the provider with the archive mounted and its game
    /// version read. Writes nothing. Throws <see cref="GameFileException"/> with the state of each file when either
    /// did not pass. The caller keeps both streams and disposes them, and disposes the returned provider, which also
    /// disposes <paramref name="archive"/>.
    /// </summary>
    /// <param name="archive">The game's archive, read by offset.</param>
    /// <param name="mappings">The mapping file, read whole when it is not longer than the loader's limit.</param>
    /// <param name="savedGameVersion">
    /// The game version saved by the last run. The provider's <see cref="VfsFileProvider.GameVersionUpdated"/> tells
    /// whether the archive's version differs from it.
    /// </param>
    VfsFileProvider Open(RandomAccessStream archive, RandomAccessStream mappings, string savedGameVersion);

    /// <summary>
    /// Saves the icons of the game in the icon store and returns the game data read from <paramref name="files"/>, a
    /// provider that <see cref="Open"/> returned. Throws <see cref="System.IO.InvalidDataException"/> when an asset
    /// the data needs cannot be read.
    /// </summary>
    Data Load(VfsFileProvider files);
}