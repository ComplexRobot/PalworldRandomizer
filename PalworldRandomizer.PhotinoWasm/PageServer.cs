using System.Net;
using System.Text.RegularExpressions;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Hosting;
using Microsoft.AspNetCore.Rewrite;
using Microsoft.AspNetCore.StaticFiles;
using Microsoft.Extensions.FileProviders;

namespace PalworldRandomizer.PhotinoWasm;

/// <summary>
/// Serves the page of the browser app from the files embedded in this assembly on a free port of the loopback address,
/// cross-origin isolated, so that the .NET runtime of the page may run threads. Serves the desktop script
/// <see cref="_desktopScript"/> in place of the browser's <see cref="_pageScript"/>.
/// </summary>
internal sealed class PageServer : IDisposable {
    /// <summary>
    /// The start of the name of each embedded file of the page, as the project file names them.
    /// </summary>
    private const string _resourceRoot = "Page";

    /// <summary>
    /// The script that the page loads by name.
    /// </summary>
    private const string _pageScript = "host.js";

    /// <summary>
    /// The script of the desktop host, which draws the window buttons before it starts the app.
    /// </summary>
    private const string _desktopScript = "photino-host.js";

    /// <summary>
    /// The address of the page, relative to the root of the server.
    /// </summary>
    private const string _pagePath = "/index.html";

    /// <summary>
    /// The media type of a file whose extension names none.
    /// </summary>
    private const string _unknownType = "application/octet-stream";

    /// <summary>
    /// The header that keeps the page apart from the windows of other origins, one of the two that make it isolated.
    /// </summary>
    private const string _openerPolicy = "Cross-Origin-Opener-Policy";

    /// <summary>
    /// The value of <see cref="_openerPolicy"/> that lets the page share its browsing context only with its origin.
    /// </summary>
    private const string _sameOrigin = "same-origin";

    /// <summary>
    /// The header that lets the page load only files that allow it, one of the two that make it isolated.
    /// </summary>
    private const string _embedderPolicy = "Cross-Origin-Embedder-Policy";

    /// <summary>
    /// The value of <see cref="_embedderPolicy"/> that asks each file of another origin to allow the page.
    /// </summary>
    private const string _requireCorp = "require-corp";

    /// <summary>
    /// The started web server.
    /// </summary>
    private readonly WebApplication _server;

    /// <summary>
    /// Keeps the started web server.
    /// </summary>
    private PageServer(WebApplication server) => _server = server;

    /// <summary>
    /// The address of the page.
    /// </summary>
    public Uri PageAddress => new(new Uri(_server.Urls.First()), _pagePath);

    /// <summary>
    /// Starts the server on a free port of the loopback address and returns once it listens.
    /// </summary>
    public static PageServer Start() {
        WebApplicationBuilder builder = WebApplication.CreateSlimBuilder();
        builder.WebHost.ConfigureKestrel(kestrel => kestrel.Listen(IPAddress.Loopback, 0));
        WebApplication server = builder.Build();
        server.UseRewriter(new RewriteOptions().AddRewrite($"^{Regex.Escape(_pageScript)}$", _desktopScript, true));
        server.UseStaticFiles(new StaticFileOptions {
            FileProvider = new EmbeddedFileProvider(typeof(PageServer).Assembly, _resourceRoot),
            ServeUnknownFileTypes = true,
            DefaultContentType = _unknownType,
            OnPrepareResponse = Isolate,
        });
        server.StartAsync().GetAwaiter().GetResult();
        return new(server);
    }

    /// <summary>
    /// Stops the server.
    /// </summary>
    public void Dispose() => _server.DisposeAsync().AsTask().GetAwaiter().GetResult();

    /// <summary>
    /// Adds the headers that make the page cross-origin isolated to the response of a file.
    /// </summary>
    private static void Isolate(StaticFileResponseContext context) {
        context.Context.Response.Headers[_openerPolicy] = _sameOrigin;
        context.Context.Response.Headers[_embedderPolicy] = _requireCorp;
    }
}