using System.Threading.Channels;
using PalworldRandomizer.Core.Serializer;

namespace PalworldRandomizer.Desktop;

/// <summary>
/// Hands the requests of the page to <see cref="IGameDataRequests"/> with the files at their paths, and writes each
/// state to the page as one line. The first icon of a loading that cannot be saved gets a line for the error log, and
/// so do all icons that the game files lack.
/// </summary>
public sealed class GameDataAnswers {
    /// <summary>
    /// Does the work on the requests.
    /// </summary>
    private readonly IGameDataRequests _requests;

    /// <summary>
    /// The states and the other lines that are still to be written. An event handler that wrote them itself would hold
    /// up the next request, and with it the reading of the input, for as long as the page reads nothing.
    /// </summary>
    private readonly Channel<string> _lines = Channel.CreateUnbounded<string>();

    /// <summary>
    /// Begins to write the states of <paramref name="requests"/> to <paramref name="toPage"/>, which other threads may
    /// use as well.
    /// </summary>
    public GameDataAnswers(IGameDataRequests requests, TextWriter toPage) {
        _requests = requests;
        _requests.StateChanged += state => _lines.Writer.TryWrite(state);
        _requests.IconLost += failure => WriteLogEntry(failure.Message);
        _requests.IconsUnreadable += WriteLogEntry;
        _ = Task.Run(() => WriteLines(toPage));
    }

    /// <summary>
    /// Begins or ends the work that <paramref name="request"/> asks for, and returns at once.
    /// </summary>
    public void Take(PageRequest request) {
        switch (request) {
            case PageRequest.Load load:
                _requests.Load(load.Request, load.SavedGameVersion, () => OpenFile(load.Archive),
                    () => OpenFile(load.Mappings));
                break;
            case PageRequest.Stop stop:
                _requests.Stop(stop.Request);
                break;
        }
    }

    /// <summary>
    /// Has <paramref name="text"/> written on one line, which the page adds to the error log because it is no state.
    /// </summary>
    private void WriteLogEntry(string text) => _lines.Writer.TryWrite(text.ReplaceLineEndings(" "));

    /// <summary>
    /// Opens the file at <paramref name="path"/> for reading. Other programs can read, write, rename and delete it
    /// meanwhile, but Windows refuses the plain rename of another file over it.
    /// </summary>
    private static FileStream OpenFile(string path) =>
        new(path, FileMode.Open, FileAccess.Read, FileShare.ReadWrite | FileShare.Delete);

    /// <summary>
    /// Writes each line to <paramref name="toPage"/>, in their order.
    /// </summary>
    private async Task WriteLines(TextWriter toPage) {
        await foreach (string line in _lines.Reader.ReadAllAsync()) {
            await toPage.WriteLineAsync(line);
        }
    }
}