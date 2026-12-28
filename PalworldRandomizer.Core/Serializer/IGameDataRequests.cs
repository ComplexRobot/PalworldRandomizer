using System.IO;
using PalworldRandomizer.Core.Randomizer;

namespace PalworldRandomizer.Core.Serializer;

/// <summary>
/// Takes the requests of the page to test the two game files and load the game data from them, and tells each state of
/// the newest request. The work runs in the background, one request after the other. A new request and
/// <see cref="Stop"/> both end the work on the request before, which tells no state after that.
/// </summary>
public interface IGameDataRequests {
    /// <summary>
    /// Raised with each state of the newest request, as the JSON text of one object on one line. The states come one
    /// at a time and in order, on a thread of the thread pool. <see cref="Load"/> and <see cref="Stop"/> wait while a
    /// handler runs, so a handler must not wait for a thread that calls them. A handler throws nothing.
    /// </summary>
    event Action<string>? StateChanged;

    /// <summary>
    /// Raised at most once for each loading, before its last state, with the first failure of the icon store to save an
    /// icon. The loading goes on without the icon. The event comes on a thread of the thread pool, and a handler throws
    /// nothing.
    /// </summary>
    event Action<Exception>? IconLost;

    /// <summary>
    /// Raised at most once for each loading, before the state <c>Ready</c>, with <see cref="Data.IconFaultText"/> when
    /// that is not null. The event comes on a thread of the thread pool, and a handler throws nothing.
    /// </summary>
    event Action<string>? IconsUnreadable;

    /// <summary>
    /// Ends the work on the request before and tests both files in the background, then loads the game data from them
    /// when both pass. Returns at once, with a task that ends once the request reads neither file any more.
    /// </summary>
    /// <param name="request">The number of the request, which each of its states carries.</param>
    /// <param name="savedGameVersion">The game version of the last loading, empty before the first.</param>
    /// <param name="archive">Opens the archive, as <see cref="IGameFileLoader.Open"/> says.</param>
    /// <param name="mappings">Opens the mapping file, as <see cref="IGameFileLoader.Open"/> says.</param>
    Task Load(int request, string savedGameVersion, Func<Stream> archive, Func<Stream> mappings);

    /// <summary>
    /// Ends the work on the request numbered <paramref name="request"/>. Does nothing when that request has ended
    /// already.
    /// </summary>
    void Stop(int request);
}