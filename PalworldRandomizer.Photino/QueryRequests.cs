using System.Net.Mime;
using System.Text;
using Nito.AsyncEx;
using PalworldRandomizer.Presentation.Wire;
using PalworldRandomizer.WebWindow;

namespace PalworldRandomizer.Photino;

/// <summary>
/// Answers each query of the renderer, which the page sends as a request and waits for, with the app's decision. The
/// path of the request starts with <see cref="_path"/>, and its query holds the text of the renderer's query.
/// </summary>
/// <param name="appThread">The thread that the app runs on.</param>
/// <param name="link">The link of the app to the renderer, which the app's thread makes.</param>
internal sealed class QueryRequests(AsyncContextThread appThread, Task<RendererLink> link) {
    /// <summary>
    /// The start of the path of each request that holds a query.
    /// </summary>
    private const string _path = "/ask/";

    /// <summary>
    /// Whether the request for <paramref name="address"/> holds a query.
    /// </summary>
    public static bool Holds(Uri address) => address.AbsolutePath.StartsWith(_path, StringComparison.Ordinal);

    /// <summary>
    /// The app's decision on the query in <paramref name="address"/>, made on the app's thread while the calling thread
    /// waits. Reports a query that is not valid to the app's error log and answers it with an empty text, which the
    /// renderer refuses.
    /// </summary>
    public PageFile Answer(Uri address) {
        string query = Uri.UnescapeDataString(address.Query.TrimStart('?'));
        string decision = appThread.Factory.Run(async () => Decide(await link, query)).GetAwaiter().GetResult();
        return new(new MemoryStream(Encoding.UTF8.GetBytes(decision)), $"{MediaTypeNames.Text.Plain}; charset=utf-8");
    }

    /// <summary>
    /// The decision of the app that <paramref name="started"/> links on <paramref name="query"/>, or an empty text
    /// when the query is not valid.
    /// </summary>
    private static string Decide(RendererLink started, string query) {
        try {
            return started.Answer(query);
        } catch (InvalidDataException invalid) {
            started.ReportError(invalid.Message);
            return "";
        }
    }
}