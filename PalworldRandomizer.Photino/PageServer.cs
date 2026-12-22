using System.Collections.Frozen;
using System.Net;
using System.Net.Mime;
using System.Net.Sockets;
using System.Text;

namespace PalworldRandomizer.Photino;

/// <summary>
/// Serves the page, its scripts and its files from the resources of this assembly on a free port of the loopback
/// interface, and answers each query of the renderer that the page posts to <see cref="_askPath"/> with the app's
/// decision, while the page waits for the answer.
/// </summary>
internal sealed class PageServer : IDisposable {
    /// <summary>
    /// The path of the address to which the page posts the text of each query.
    /// </summary>
    private const string _askPath = "/ask";

    /// <summary>
    /// The name of the page.
    /// </summary>
    private const string _pageName = "index.html";

    /// <summary>
    /// The key of the query of the page's address that names the side of the window buttons.
    /// </summary>
    private const string _sideKey = "buttons";

    /// <summary>
    /// The type of the content of each kind of file that the page loads, by the file's extension.
    /// </summary>
    private static readonly FrozenDictionary<string, string> _contentTypes = new Dictionary<string, string> {
        [".html"] = MediaTypeNames.Text.Html,
        [".js"] = MediaTypeNames.Text.JavaScript,
        [".css"] = MediaTypeNames.Text.Css,
        [".woff2"] = MediaTypeNames.Font.Woff2,
        [".ttf"] = MediaTypeNames.Font.Ttf,
        [".png"] = MediaTypeNames.Image.Png,
        [".ico"] = MediaTypeNames.Image.Icon,
        [".txt"] = MediaTypeNames.Text.Plain,
    }.ToFrozenDictionary();

    /// <summary>
    /// The listener that takes the requests of the page.
    /// </summary>
    private readonly HttpListener _listener = new();

    /// <summary>
    /// The app's decision on the text of a query.
    /// </summary>
    private readonly Func<string, string> _answer;

    /// <summary>
    /// The timeline of the start.
    /// </summary>
    private readonly StartTimeline _timeline;

    /// <summary>
    /// The address of the folder that the server serves.
    /// </summary>
    private readonly Uri _root = new($"http://localhost:{FreePort()}/");

    /// <summary>
    /// Starts serving, with <paramref name="answer"/> making the app's decision on each query.
    /// </summary>
    public PageServer(Func<string, string> answer, StartTimeline timeline) {
        _answer = answer;
        _timeline = timeline;
        _listener.Prefixes.Add(_root.ToString());
        _listener.Start();
        _ = ServeAsync();
    }

    /// <summary>
    /// The address of the page, whose query names the side of the window buttons.
    /// </summary>
    public Uri PageAddress(WindowButtonSide side) => new(_root, $"{_pageName}?{_sideKey}={side}");

    /// <inheritdoc/>
    public void Dispose() => _listener.Close();

    /// <summary>
    /// A port of the loopback interface that no listener holds right now.
    /// </summary>
    private static int FreePort() {
        using TcpListener probe = new(IPAddress.Loopback, 0);
        probe.Start();
        return ((IPEndPoint)probe.LocalEndpoint).Port;
    }

    /// <summary>
    /// Writes <paramref name="text"/> as the UTF-8 body of the response.
    /// </summary>
    private static void WriteText(HttpListenerResponse response, string text) {
        response.ContentType = $"{MediaTypeNames.Text.Plain}; charset=utf-8";
        response.OutputStream.Write(Encoding.UTF8.GetBytes(text));
    }

    /// <summary>
    /// Answers each request on a thread of the pool until the listener closes.
    /// </summary>
    private async Task ServeAsync() {
        try {
            while (true) {
                HttpListenerContext context = await _listener.GetContextAsync();
                _ = Task.Run(() => Respond(context));
            }
        } catch (HttpListenerException) when (!_listener.IsListening) {
            return;
        } catch (ObjectDisposedException) {
            return;
        }
    }

    /// <summary>
    /// Answers a query with the app's decision, and every other request with the resource that its path names, or
    /// with 404 when no resource has that name.
    /// </summary>
    private void Respond(HttpListenerContext context) {
        long before = System.Diagnostics.Stopwatch.GetTimestamp();
        string path = context.Request.Url?.AbsolutePath ?? "";
        _timeline.Mark($"request {path}");

        try {
            RespondTo(context, path);
        } finally {
            _timeline.Mark($"answered {path} in "
                + $"{System.Diagnostics.Stopwatch.GetElapsedTime(before).TotalMilliseconds:F1} ms");
        }
    }

    /// <summary>
    /// Answers the request for <paramref name="path"/>.
    /// </summary>
    private void RespondTo(HttpListenerContext context, string path) {
        using HttpListenerResponse response = context.Response;

        if (path == _askPath) {
            Answer(context.Request, response);
            return;
        }

        using Stream? file = Environment.GetEnvironmentVariable("PHOTINO_NO_SYMBOL_FONT") is not null
            && path.Contains("FluentSystemIcons", StringComparison.Ordinal)
            ? null
            : typeof(PageServer).Assembly.GetManifestResourceStream(path.TrimStart('/'));

        if (file is null || !_contentTypes.TryGetValue(Path.GetExtension(path), out string? contentType)) {
            response.StatusCode = (int)HttpStatusCode.NotFound;
            return;
        }

        response.ContentType = contentType;
        file.CopyTo(response.OutputStream);
    }

    /// <summary>
    /// Answers the query in the body of <paramref name="request"/> with the app's decision, or with 400 and the reason
    /// when the body is no valid query.
    /// </summary>
    private void Answer(HttpListenerRequest request, HttpListenerResponse response) {
        using StreamReader reader = new(request.InputStream, Encoding.UTF8);
        string query = reader.ReadToEnd();

        try {
            WriteText(response, _answer(query));
        } catch (InvalidDataException invalid) {
            response.StatusCode = (int)HttpStatusCode.BadRequest;
            WriteText(response, invalid.Message);
        }
    }
}