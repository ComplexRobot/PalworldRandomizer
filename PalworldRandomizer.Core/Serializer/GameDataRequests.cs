using System.IO;
using System.Text.Json;
using PalworldRandomizer.Core.Randomizer;

namespace PalworldRandomizer.Core.Serializer;

/// <summary>
/// Takes the requests of the page to test the two game files and load the game data from them, and tells each state of
/// the newest request. The work runs in the background, one request after the other. A new request and
/// <see cref="Stop"/> both end the work on the request before, which tells no state after that.
/// </summary>
/// <remarks>
/// A host keeps one object for as long as it runs. It builds the object with a <see cref="GameFileLoader"/> that has
/// the icon store of the host, subscribes to <see cref="StateChanged"/>, and then calls <see cref="Load"/> and
/// <see cref="Stop"/> in the order in which the page sends its requests. For example, the desktop app opens each path
/// with <c>FileShare.ReadWrite | FileShare.Delete</c>, so that Steam can replace the file meanwhile:
/// <code>
/// GameDataRequests requests = new(new GameFileLoader(new FileIconStore(UAssetData.ImagesPath())));
/// requests.StateChanged += WriteLine;
/// requests.Load(request, gameVersion, () => OpenFile(archivePath), () => OpenFile(mappingsPath));
/// </code>
/// </remarks>
/// <param name="loader">Tests the files and loads the game data.</param>
public sealed class GameDataRequests(IGameFileLoader loader) {
    /// <summary>Held while a request begins or ends and while a state is told.</summary>
    private readonly Lock _lock = new();

    /// <summary>The newest request, or null before the first.</summary>
    private Request? _newest;

    /// <summary>The work on the newest request, which waits for the work on every earlier one.</summary>
    private Task _work = Task.CompletedTask;

    /// <summary>
    /// Raised with each state of the newest request, as the JSON text of one object on one line. The states come one
    /// at a time and in order, on a thread of the thread pool. <see cref="Load"/> and <see cref="Stop"/> wait while a
    /// handler runs, so a handler must not wait for a thread that calls them. A handler throws nothing.
    /// </summary>
    public event Action<string>? StateChanged;

    /// <summary>
    /// The game data of the last loading that ended with the state <c>Ready</c>, or null before the first.
    /// </summary>
    public Data? GameData { get; private set; }

    /// <summary>
    /// Ends the work on the request before and tests both files in the background, then loads the game data from them
    /// when both pass. Returns at once, with a task that ends once the request reads neither file any more.
    /// </summary>
    /// <param name="request">The number of the request, which each of its states carries.</param>
    /// <param name="savedGameVersion">The game version of the last loading, empty before the first.</param>
    /// <param name="archive">Opens the archive, as <see cref="IGameFileLoader.Open"/> says.</param>
    /// <param name="mappings">Opens the mapping file, as <see cref="IGameFileLoader.Open"/> says.</param>
    public Task Load(int request, string savedGameVersion, Func<Stream> archive, Func<Stream> mappings) {
        lock (_lock) {
            _newest?.Stop.Cancel();
            _newest = new(request, savedGameVersion);
            _work = Work(_work, _newest, archive, mappings);
            return _work;
        }
    }

    /// <summary>
    /// Ends the work on the request numbered <paramref name="request"/>. Does nothing when that request has ended
    /// already.
    /// </summary>
    public void Stop(int request) {
        lock (_lock) {
            if (_newest?.Number == request) {
                _newest.Stop.Cancel();
            }
        }
    }

    /// <summary>
    /// Waits for the work on the <paramref name="earlier"/> requests, then does that on <paramref name="request"/> and
    /// tells its states.
    /// </summary>
    private async Task Work(Task earlier, Request request, Func<Stream> archive, Func<Stream> mappings) {
        await earlier.ConfigureAwait(ConfigureAwaitOptions.SuppressThrowing | ConfigureAwaitOptions.ForceYielding);
        Tell(request, new { Kind = nameof(StateKind.Testing), Request = request.Number });
        var loading = Task.Run(() => LoadData(request, archive, mappings));
        await ((Task)loading).ConfigureAwait(ConfigureAwaitOptions.SuppressThrowing);
        End(request, loading);
    }

    /// <summary>
    /// Tests both files and returns the game data from them. The archive is closed when the method ends.
    /// </summary>
    private Data LoadData(Request request, Func<Stream> archive, Func<Stream> mappings) {
        using VfsFileProvider files = loader.Open(archive, mappings, request.SavedGameVersion, request.Stop.Token);
        request.GameVersion = files.GameVersion;
        Tell(request, new { Kind = nameof(StateKind.Loading), Request = request.Number, request.GameVersion });
        return loader.Load(files);
    }

    /// <summary>
    /// Keeps the game data that <paramref name="loading"/> gave and tells the last state of
    /// <paramref name="request"/>, unless the request was stopped. Every exception reaches the page: the states of the
    /// files, or the text of any other one for the error log.
    /// </summary>
    private void End(Request request, Task<Data> loading) {
        lock (_lock) {
            if (loading.IsCompletedSuccessfully && !request.Stop.IsCancellationRequested) {
                GameData = loading.Result;
            }

            Tell(request, loading.Exception?.InnerException switch {
                null => new { Kind = nameof(StateKind.Ready), Request = request.Number, request.GameVersion },
                GameFileException refusal => new {
                    Kind = nameof(StateKind.Refused),
                    Request = request.Number,
                    Archive = refusal.Archive.ToString(),
                    Mappings = refusal.Mappings.ToString(),
                    refusal.GameVersion,
                },
                Exception failure => (object)new {
                    Kind = nameof(StateKind.LoadingFailed),
                    Request = request.Number,
                    GameVersion = request.GameVersion ?? "",
                    Error = failure.ToString(),
                },
            });
        }
    }

    /// <summary>
    /// Raises <see cref="StateChanged"/> with the JSON text of <paramref name="state"/>, unless
    /// <paramref name="request"/> was stopped.
    /// </summary>
    private void Tell(Request request, object state) {
        lock (_lock) {
            if (!request.Stop.IsCancellationRequested) {
                StateChanged?.Invoke(JsonSerializer.Serialize(state));
            }
        }
    }

    /// <summary>
    /// The kinds of states, by the names that the page knows.
    /// </summary>
    private enum StateKind {
        /// <summary>The test has begun.</summary>
        Testing,
        /// <summary>At least one file did not pass.</summary>
        Refused,
        /// <summary>Both files passed, and the loading has begun.</summary>
        Loading,
        /// <summary>The game data is loaded.</summary>
        Ready,
        /// <summary>The loading ended with an error.</summary>
        LoadingFailed,
    }

    /// <summary>
    /// A request of the page to test and load the game files.
    /// </summary>
    /// <param name="number">The number that the page gave the request.</param>
    /// <param name="savedGameVersion">The game version of the last loading.</param>
    private sealed class Request(int number, string savedGameVersion) {
        /// <summary>The number that the page gave the request.</summary>
        public int Number { get; } = number;

        /// <summary>The game version of the last loading.</summary>
        public string SavedGameVersion { get; } = savedGameVersion;

        /// <summary>Signaled when the work on the request has to end.</summary>
        public CancellationTokenSource Stop { get; } = new();

        /// <summary>The game version in the archive, or null until both files have passed.</summary>
        public string? GameVersion { get; set; }
    }
}