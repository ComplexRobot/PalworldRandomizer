namespace ServicesTests;

/// <summary>
/// A review trial of the check Abbreviations in names, with names that fail and names that pass.
/// </summary>
internal static class ReviewAbbreviationTrial {
    /// <summary>
    /// A host of the trial.
    /// </summary>
    public interface IHTMLHost {
        /// <summary>
        /// The width of the host.
        /// </summary>
        int Width { get; }
    }

    /// <summary>
    /// A second host of the trial.
    /// </summary>
    public interface IAppHost {
        /// <summary>
        /// The height of the host.
        /// </summary>
        int Height { get; }
    }

    /// <summary>
    /// A panel of the trial.
    /// </summary>
    public static class IUIPanel {
        /// <summary>
        /// The size of the panel.
        /// </summary>
        public static int Size => 1;
    }

    /// <summary>
    /// Whether the trial's view is ready.
    /// </summary>
    public static bool UIIsReady => true;

    /// <summary>
    /// The trial's stream as text.
    /// </summary>
    public static string IOAsText => "stream";

    /// <summary>
    /// The size of the trial's stream.
    /// </summary>
    public static int IoStream => 2;

    /// <summary>
    /// The color of the trial's view.
    /// </summary>
    public static int UiColor => 3;

    /// <summary>
    /// The trial's request.
    /// </summary>
    public static int XMLHttpRequest => 4;

    /// <summary>
    /// The trial's address in Base64.
    /// </summary>
    public static int Base64URL => 5;

    /// <summary>
    /// The trial's encoder.
    /// </summary>
    public static int UTF8Encoder => 6;

    /// <summary>
    /// The trial's color with its alpha.
    /// </summary>
    public static int ARGBColor => 7;

    /// <summary>
    /// The trial's network address.
    /// </summary>
    public static int IPv4Address => 8;

    /// <summary>
    /// The trial's certificate.
    /// </summary>
    public static int X509Certificate => 9;

    /// <summary>
    /// The trial's token.
    /// </summary>
    public static int OAuthToken => 10;

    /// <summary>
    /// The number of the trial's views.
    /// </summary>
    public static int ToUIs => 11;

    /// <summary>
    /// The item itself.
    /// </summary>
    public static TID Echo<TID>(TID item) => item;
}