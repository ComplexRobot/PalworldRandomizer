using System.Globalization;
using NeoAstra;
using PalworldRandomizer.Presentation.Startup;

namespace PalworldRandomizer.NeoHost;

/// <summary>
/// Lets the system move, resize, minimize, maximize, restore and close the window for the page's own controls.
/// </summary>
internal sealed class WindowFrame : IHostWindow {
    /// <summary>
    /// The window.
    /// </summary>
    private readonly NeoWindow _window;

    /// <summary>
    /// The dispatcher of the window's thread.
    /// </summary>
    private readonly NeoDispatcher _dispatcher;

    /// <summary>
    /// Whether the window is maximized.
    /// </summary>
    private volatile bool _isMaximized;

    /// <summary>
    /// Serves <paramref name="window"/> on the thread of <paramref name="dispatcher"/>.
    /// </summary>
    public WindowFrame(NeoWindow window, NeoDispatcher dispatcher) {
        _window = window;
        _dispatcher = dispatcher;
        window.StateChanged += (_, change) => _isMaximized = change.NewState == NeoWindowState.Maximized;
    }

    /// <inheritdoc/>
    public bool IsMaximized {
        get => _isMaximized;
        set => _dispatcher.Post(() => _window.State = value ? NeoWindowState.Maximized : NeoWindowState.Normal);
    }

    /// <inheritdoc/>
    public void Minimize() => _dispatcher.Post(_window.Minimize);

    /// <inheritdoc/>
    public void Close() => _dispatcher.Post(_window.Close);

    /// <summary>
    /// Hands the drag to the system: a move of the window, or a resize at the edges that follow the point in
    /// <paramref name="text"/>. The system's own loop starts after the web view's event ended.
    /// </summary>
    public void StartDrag(string text) => _dispatcher.Post(() => {
        string[] parts = text.Split(',');
        string edges = string.Join(' ', parts.Skip(2));

        if (OperatingSystem.IsWindows() && !_isMaximized && !Program.HasFault("late-drag")) {
            WindowsDrag.CatchUp(_window, int.Parse(parts[0], CultureInfo.InvariantCulture),
                int.Parse(parts[1], CultureInfo.InvariantCulture), edges);
        }

        try {
            if (Edge(edges) is NeoWindowResizeEdge edge) {
                _window.BeginResize(edge);
            } else {
                _window.BeginDrag();
            }
        } catch (InvalidOperationException error) {
            Console.WriteLine($"Drag not started: {error.Message}");
        }
    });

    /// <summary>
    /// The edge or the corner that the page names, or null when it names none.
    /// </summary>
    private static NeoWindowResizeEdge? Edge(string names) => names switch {
        "Left" => NeoWindowResizeEdge.Left,
        "Top" => NeoWindowResizeEdge.Top,
        "Right" => NeoWindowResizeEdge.Right,
        "Bottom" => NeoWindowResizeEdge.Bottom,
        "Left Top" => NeoWindowResizeEdge.TopLeft,
        "Right Top" => NeoWindowResizeEdge.TopRight,
        "Left Bottom" => NeoWindowResizeEdge.BottomLeft,
        "Right Bottom" => NeoWindowResizeEdge.BottomRight,
        _ => null,
    };
}
