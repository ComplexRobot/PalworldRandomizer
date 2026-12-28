using System.IO;
using System.Text.Json;
using PalworldRandomizer.Core.Randomizer;

namespace PalworldRandomizer.Core.Serializer;

/// <summary>
/// Works on the requests of the page with <paramref name="loader"/> and keeps the game data of the last loading.
/// </summary>
/// <remarks>
/// A host keeps one object for as long as it runs. It builds the object with a <see cref="GameFileLoader"/> that has
/// the icon store of the host, subscribes to <see cref="StateChanged"/>, and then calls <see cref="Load"/> and
/// <see cref="Stop"/> in the order in which the page sends its requests.
/// </remarks>
/// <param name="loader">Tests the files and loads the game data.</param>
public sealed class GameDataRequests(IGameFileLoader loader) : IGameDataRequests {
    /// <summary>Held while a request begins or ends and while a state is told.</summary>
    private readonly Lock _lock = new();

    /// <summary>The newest request, or null before the first.</summary>
    private Request? _newest;

    /// <summary>The work on the newest request, which waits for the work on every earlier one.</summary>
    private Task _work = Task.CompletedTask;

    /// <inheritdoc/>
    public event Action<string>? StateChanged;

    /// <inheritdoc/>
    public event Action<Exception>? IconLost;

    /// <inheritdoc/>
    public event Action<string>? IconsUnreadable;

    /// <summary>
    /// The game data of the last loading that ended with the state <c>Ready</c>, or null before the first.
    /// </summary>
    public Data? GameData { get; private set; }

    /// <inheritdoc/>
    public Task Load(int request, string savedGameVersion, Func<Stream> archive, Func<Stream> mappings) {
        lock (_lock) {
            _newest?.Stop.Cancel();
            _newest = new(request, savedGameVersion);
            _work = Work(_work, _newest, archive, mappings);
            return _work;
        }
    }

    /// <inheritdoc/>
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
        var loading = Task.Run(() => {
            Data game = LoadData(request, archive, mappings);
            return (Game: game, Text: ReadyText(request, game));
        });
        await ((Task)loading).ConfigureAwait(ConfigureAwaitOptions.SuppressThrowing);
        End(request, loading);
    }

    /// <summary>
    /// Tests both files and returns the game data from them. Raises <see cref="IconLost"/> after a loading that could
    /// not save an icon, also when it failed, and <see cref="IconsUnreadable"/> after one whose game data has faults of
    /// the icons. The archive is closed when the method ends.
    /// </summary>
    private Data LoadData(Request request, Func<Stream> archive, Func<Stream> mappings) {
        using VfsFileProvider files = loader.Open(archive, mappings, request.SavedGameVersion, request.Stop.Token);
        request.GameVersion = files.GameVersion;
        Tell(request, new { Kind = nameof(StateKind.Loading), Request = request.Number, request.GameVersion });

        try {
            Data data = loader.Load(files);

            if (data.IconFaultText is string faults) {
                IconsUnreadable?.Invoke(faults);
            }

            return data;
        } finally {
            if (files.IconFailure is Exception failure) {
                IconLost?.Invoke(failure);
            }
        }
    }

    /// <summary>
    /// The JSON text of the state <c>Ready</c> of <paramref name="request"/>, which hands the page the lists of
    /// <paramref name="game"/>. The work writes this long text before it tells the state, because a new request waits
    /// while a state is told.
    /// </summary>
    private static string ReadyText(Request request, Data game) => JsonSerializer.Serialize(new {
        Kind = nameof(StateKind.Ready),
        Request = request.Number,
        request.GameVersion,
        Lists = new GameLists(game),
    });

    /// <summary>
    /// Keeps the game data that <paramref name="loading"/> gave and tells the last state of
    /// <paramref name="request"/>, unless the request was stopped.
    /// </summary>
    private void End(Request request, Task<(Data Game, string Text)> loading) {
        lock (_lock) {
            if (request.Stop.IsCancellationRequested) {
                return;
            }

            if (loading.IsCompletedSuccessfully) {
                (GameData, string text) = loading.Result;
                TellText(request, text);
            } else {
                Tell(request, StateAfter(loading.Exception!.InnerException!, request));
            }
        }
    }

    /// <summary>
    /// The last state of <paramref name="request"/>, which ended with <paramref name="failure"/>. The text of every
    /// exception reaches the page for the error log, and that of a refusal comes with the states of the files.
    /// </summary>
    private static object StateAfter(Exception failure, Request request) => failure is GameFileException refusal
        ? new {
            Kind = nameof(StateKind.Refused),
            Request = request.Number,
            Archive = refusal.Archive.ToString(),
            Mappings = refusal.Mappings.ToString(),
            refusal.GameVersion,
            Error = refusal.ToString(),
        }
        : new {
            Kind = nameof(StateKind.LoadingFailed),
            Request = request.Number,
            GameVersion = request.GameVersion ?? "",
            Error = failure.ToString(),
        };

    /// <summary>
    /// Raises <see cref="StateChanged"/> with the JSON text of <paramref name="state"/>, unless
    /// <paramref name="request"/> was stopped.
    /// </summary>
    private void Tell(Request request, object state) => TellText(request, JsonSerializer.Serialize(state));

    /// <summary>
    /// Raises <see cref="StateChanged"/> with <paramref name="text"/>, unless <paramref name="request"/> was stopped.
    /// </summary>
    private void TellText(Request request, string text) {
        lock (_lock) {
            if (!request.Stop.IsCancellationRequested) {
                StateChanged?.Invoke(text);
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