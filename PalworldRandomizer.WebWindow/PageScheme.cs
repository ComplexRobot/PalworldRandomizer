using Photino.NET;

namespace PalworldRandomizer.WebWindow;

/// <summary>
/// Hands the page of a window its files inside the process, through a custom scheme of Photino, so that no port opens.
/// On Windows the scheme is http with a host that no server has, whose requests Photino answers before they leave the
/// web view, because WebView2 loads no page from a scheme that is not registered with it.
/// </summary>
public static class PageScheme {
    /// <summary>
    /// The address of the folder of the page.
    /// </summary>
    private static readonly Uri _root = new(OperatingSystem.IsWindows() ? "http://app.localhost/" : "app://localhost/");

    /// <summary>
    /// Lets <paramref name="open"/> answer each request of the page of <paramref name="window"/>, given by its
    /// address, on the thread of the window, and gives the window the page at <paramref name="address"/>, relative to
    /// the folder of the page.
    /// </summary>
    public static void Serve(PhotinoWindow window, string address, Func<Uri, PageFile> open) {
        _ = window.RegisterCustomSchemeHandler(_root.Scheme, Answer);
        _ = window.Load(new Uri(_root, address));

        Stream Answer(object sender, string scheme, string url, out string contentType) {
            Uri address = new(url);
            StartLog.Write($"ask:{address.AbsolutePath} {DateTimeOffset.UtcNow.ToUnixTimeMilliseconds()}");
            PageFile file = open(address);
            StartLog.Write($"given:{address.AbsolutePath}:{file.Content.Length} {DateTimeOffset.UtcNow.ToUnixTimeMilliseconds()}");
            contentType = file.ContentType;
            return file.Content;
        }
    }
}