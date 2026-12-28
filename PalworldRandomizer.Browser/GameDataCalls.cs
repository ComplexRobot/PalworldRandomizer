using System.Runtime.InteropServices.JavaScript;
using PalworldRandomizer.Core.Serializer;

namespace PalworldRandomizer.Browser;

/// <summary>
/// The calls with which the page asks .NET to test the two game files and to load the game data from them. Each gives
/// the page a promise, because the page cannot wait for .NET. .NET takes the calls in their order.
/// </summary>
internal static partial class GameDataCalls {
    /// <summary>The name of the archive in the object with the files of a request.</summary>
    private const string _archiveName = "Archive";

    /// <summary>The name of the mapping file in the object with the files of a request.</summary>
    private const string _mappingsName = "Mappings";

    /// <summary>Takes the requests of the page.</summary>
    private static readonly IGameDataRequests _requests
        = new GameDataRequests(new GameFileLoader(new PageIconStore()));

    /// <summary>
    /// Hands each state of a request to <paramref name="tell"/> from now on, as the JSON text that
    /// <see cref="IGameDataRequests.StateChanged"/> describes, and each text for the error log to
    /// <paramref name="log"/>. The functions must not throw. The page calls this once, before its first request.
    /// </summary>
    [JSExport]
    public static Task Listen([JSMarshalAs<JSType.Function<JSType.String>>] Action<string> tell,
        [JSMarshalAs<JSType.Function<JSType.String>>] Action<string> log) {
        _requests.StateChanged += tell;
        _requests.IconsUnreadable += log;
        return Task.CompletedTask;
    }

    /// <summary>
    /// Ends the work on the request before, tests both files and loads the game data from them when both pass. The
    /// promise settles once .NET has let go of the files.
    /// </summary>
    /// <param name="request">The number of the request, which each of its states carries.</param>
    /// <param name="savedGameVersion">The game version of the last loading, empty before the first.</param>
    /// <param name="files">
    /// An object with the properties <c>Archive</c> and <c>Mappings</c>, each a <c>File</c>. The page makes a new
    /// object for each request, because .NET lets go of it with the request.
    /// </param>
    [JSExport]
    public static async Task Load(int request, string savedGameVersion, JSObject files) {
        using (files) {
            await _requests.Load(request, savedGameVersion, () => PickedFile.Open(files, _archiveName),
                () => PickedFile.Open(files, _mappingsName));
        }
    }

    /// <summary>
    /// Ends the work on the request numbered <paramref name="request"/>, if it has not ended yet.
    /// </summary>
    [JSExport]
    public static Task Stop(int request) {
        _requests.Stop(request);
        return Task.CompletedTask;
    }
}