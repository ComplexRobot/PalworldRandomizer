using System.Collections.Frozen;
using System.Drawing;
using System.Globalization;
using Nito.AsyncEx;
using PalworldRandomizer.Presentation.Wire;
using Photino.NET;

namespace PalworldRandomizer.Photino;

/// <summary>
/// Takes the messages of the page's host script through Photino on the window's thread: hands the renderer's reports
/// and errors to the app's link on the app's thread, draws the app's window once the page is ready, and minimizes,
/// maximizes, closes and moves the window for its buttons and move area.
/// </summary>
/// <param name="window">The window that shows the page.</param>
/// <param name="appThread">The thread that the app runs on.</param>
/// <param name="link">The link of the app to the renderer, which the app's thread makes.</param>
/// <param name="timeline">The timeline of the start.</param>
internal sealed class HostChannel(PhotinoWindow window, AsyncContextThread appThread, Task<RendererLink> link,
    StartTimeline timeline) {
    /// <summary>
    /// The character between the tag of a message and its text.
    /// </summary>
    private const char _separator = ':';

    /// <summary>
    /// The character between the two coordinates of a point on the screen.
    /// </summary>
    private const char _coordinateSeparator = ',';

    /// <summary>
    /// The pixels per inch of a screen at 100 percent scale.
    /// </summary>
    private const double _standardDpi = 96;

    /// <summary>
    /// The kind of each tag.
    /// </summary>
    private static readonly FrozenDictionary<string, HostMessageKind> _kinds =
        Enum.GetValues<HostMessageKind>().ToFrozenDictionary(static kind => kind.ToString());

    /// <summary>
    /// The place of the window when the left button went down on the move area.
    /// </summary>
    private Point _windowStart;

    /// <summary>
    /// The point on the screen where the left button went down on the move area.
    /// </summary>
    private Point _pointerStart;

    /// <summary>
    /// Handles the message, which starts with the tag of its kind. Reports a message with an unknown tag to the app's
    /// error log.
    /// </summary>
    public void Receive(object? _, string message) {
        string[] parts = message.Split(_separator, 2);
        string text = parts.ElementAtOrDefault(1) ?? "";

        if (!_kinds.TryGetValue(parts[0], out HostMessageKind kind)) {
            OnAppThread(started => started.ReportError("The page handed the host a message of no known kind: "
                + message));
            return;
        }

        if (kind != HostMessageKind.Timing) {
            timeline.Mark($"received {kind} of {text.Length} chars");
        }

        switch (kind) {
            case HostMessageKind.Timing:
                timeline.PageMark(text);
                break;
            case HostMessageKind.Ready:
                OnAppThread(started => {
                    timeline.Mark("draw begins");
                    started.Draw();
                    timeline.Mark("draw returned");
                });
                break;
            case HostMessageKind.Report:
                OnAppThread(started => started.Receive(text));
                break;
            case HostMessageKind.Error:
                OnAppThread(started => started.ReportError(text));
                break;
            case HostMessageKind.Minimize:
                window.SetMinimized(true);
                break;
            case HostMessageKind.Maximize:
                window.SetMaximized(!window.Maximized);
                break;
            case HostMessageKind.Close:
                window.Close();
                break;
            case HostMessageKind.MoveStart:
                _windowStart = window.Location;
                _pointerStart = ScreenPoint(text);
                break;
            case HostMessageKind.MoveTo:
                Move(ScreenPoint(text));
                break;
        }
    }

    /// <summary>
    /// The point on the screen in <paramref name="text"/>, two whole numbers of CSS pixels.
    /// </summary>
    private static Point ScreenPoint(string text) {
        int[] coordinates = [.. text.Split(_coordinateSeparator).Select(static coordinate =>
            int.Parse(coordinate, CultureInfo.InvariantCulture))];
        return new(coordinates[0], coordinates[1]);
    }

    /// <summary>
    /// Moves the window by the distance from the point where the left button went down to <paramref name="pointer"/>.
    /// On Windows the window's place counts in device pixels and the page's points in CSS pixels, so the distance
    /// grows by the scale of the window's screen there.
    /// </summary>
    private void Move(Point pointer) {
        double scale = OperatingSystem.IsWindows() ? window.ScreenDpi / _standardDpi : 1;
        window.Location = new(_windowStart.X + (int)Math.Round((pointer.X - _pointerStart.X) * scale),
            _windowStart.Y + (int)Math.Round((pointer.Y - _pointerStart.Y) * scale));
    }

    /// <summary>
    /// Runs <paramref name="action"/> on the app's link on the app's thread, once the app's thread made the link.
    /// </summary>
    private void OnAppThread(Action<RendererLink> action) => _ = appThread.Factory.Run(async () => action(await link));
}