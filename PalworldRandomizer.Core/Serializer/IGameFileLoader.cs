using System.IO;
using PalworldRandomizer.Core.Randomizer;

namespace PalworldRandomizer.Core.Serializer;

/// <summary>
/// Opens the two game files the user gives, the archive and the mapping file, and loads the game data from them. Both
/// methods block for seconds to minutes, so a caller runs them on a background thread, one at a time.
/// </summary>
public interface IGameFileLoader {
    /// <summary>
    /// Opens and checks both files, whatever the other one gave, and returns the provider with the archive mounted and
    /// its game version read. Writes nothing. Throws <see cref="GameFileException"/> with the state of each file when
    /// either did not pass, whatever is wrong with it. The mapping file is closed when the method ends, and so is the
    /// archive when the method throws. The caller disposes the returned provider, which closes the archive.
    /// </summary>
    /// <param name="archive">
    /// Opens the game's archive on a thread of the thread pool. It throws <see cref="IOException"/>,
    /// <see cref="UnauthorizedAccessException"/>, <see cref="ArgumentException"/> or
    /// <see cref="NotSupportedException"/> when the system does not open the file, and the reads of its stream throw
    /// one of the first two when the system stops giving the file. The stream must take a seek and then an
    /// asynchronous read.
    /// </param>
    /// <param name="mappings">
    /// Opens the mapping file in the same way. It is read whole when it is not longer than the loader's limit.
    /// </param>
    /// <param name="savedGameVersion">
    /// The game version saved by the last run. The provider's <see cref="VfsFileProvider.GameVersionUpdated"/> tells
    /// whether the archive's version differs from it.
    /// </param>
    /// <param name="stop">
    /// Ends the method soon with an <see cref="OperationCanceledException"/>. It also refuses every later read of the
    /// returned provider, which ends <see cref="Load"/> soon.
    /// </param>
    VfsFileProvider Open(Func<Stream> archive, Func<Stream> mappings, string savedGameVersion, CancellationToken stop);

    /// <summary>
    /// Saves the icons of the game in the icon store and returns the game data read from <paramref name="files"/>, a
    /// provider that <see cref="Open"/> returned. The data reads nothing from the provider later, so the caller can
    /// dispose it. Throws when it cannot read an asset, and the type of the exception depends on the fault. A fault in
    /// what the game holds only for the icons or the lists of the page throws nothing, and <see cref="Data.FaultText"/>
    /// tells it. A name table of another language than English that cannot be read throws nothing either, and gives the
    /// English names without a note.
    /// </summary>
    Data Load(VfsFileProvider files);
}