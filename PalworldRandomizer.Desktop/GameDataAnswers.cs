using System.Threading.Channels;
using PalworldRandomizer.Core.Serializer;

namespace PalworldRandomizer.Desktop;

/// <summary>
/// Hands the requests of the page to <see cref="GameDataRequests"/> with the files at their paths, and writes each
/// state to the page as one line.
/// </summary>
public sealed class GameDataAnswers {
    /// <summary>
    /// Does the work on the requests.
    /// </summary>
    private readonly GameDataRequests _requests;

    /// <summary>
    /// The states that are still to be written. An event handler that wrote them itself would hold up the next request,
    /// and with it the reading of the input, for as long as the page reads nothing.
    /// </summary>
    private readonly Channel<string> _states = Channel.CreateUnbounded<string>();

    /// <summary>
    /// Begins to write the states of <paramref name="requests"/> to <paramref name="toPage"/>, which other threads may
    /// use as well.
    /// </summary>
    public GameDataAnswers(GameDataRequests requests, TextWriter toPage) {
        _requests = requests;
        _requests.StateChanged += state => _states.Writer.TryWrite(state);
        _ = Task.Run(() => WriteStates(toPage));
    }

    /// <summary>
    /// Begins or ends the work that <paramref name="request"/> asks for, and returns at once.
    /// </summary>
    public void Take(PageRequest request) {
        switch (request) {
            case PageRequest.Load load:
                _requests.Load(load.Request, load.GameVersion, () => OpenFile(load.Archive),
                    () => OpenFile(load.Mappings));
                break;
            case PageRequest.Stop stop:
                _requests.Stop(stop.Request);
                break;
        }
    }

    /// <summary>
    /// Opens the file at <paramref name="path"/> for reading. Other programs can read, write, replace and delete it
    /// meanwhile, as Steam does during an update of the game.
    /// </summary>
    private static FileStream OpenFile(string path) =>
        new(path, FileMode.Open, FileAccess.Read, FileShare.ReadWrite | FileShare.Delete);

    /// <summary>
    /// Writes each state to <paramref name="toPage"/> as one line, in their order.
    /// </summary>
    private async Task WriteStates(TextWriter toPage) {
        await foreach (string state in _states.Reader.ReadAllAsync()) {
            await toPage.WriteLineAsync(state);
        }
    }
}