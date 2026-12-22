using System.Drawing;
using System.Globalization;
using Photino.NET;
using Monitor = Photino.NET.Monitor;

namespace PalworldRandomizer.Photino;

/// <summary>
/// Does for the frameless window what the frame of the system would do: it moves and resizes the window along with a
/// drag of the pointer, and maximizes and restores it.
/// </summary>
/// <param name="window">The frameless window.</param>
internal sealed class WindowFrame(PhotinoWindow window) {
    /// <summary>
    /// The character between the parts of the text of a drag.
    /// </summary>
    private const char _separator = ',';

    /// <summary>
    /// The number of the parts of the text of a drag that hold the point on the screen, before the names of the edges.
    /// </summary>
    private const int _pointParts = 2;

    /// <summary>
    /// The pixels per inch of a screen at 100 percent scale.
    /// </summary>
    private const double _standardDpi = 96;

    /// <summary>
    /// The place and the size of the window when the drag started.
    /// </summary>
    private Rectangle _dragStart;

    /// <summary>
    /// The point on the screen where the drag started.
    /// </summary>
    private Point _pointerStart;

    /// <summary>
    /// The edges that the drag moves.
    /// </summary>
    private WindowEdges _edges;

    /// <summary>
    /// The place and the size that the maximized window returns to, or null while the window is not maximized. Is kept
    /// only on macOS, where Photino maximizes a window but does not tell that it is maximized.
    /// </summary>
    private Rectangle? _restored;

    /// <summary>
    /// The place and the size of the window.
    /// </summary>
    private Rectangle Bounds {
        get => new(window.Location, window.Size);
        set {
            window.Size = value.Size;
            window.Location = value.Location;
        }
    }

    /// <summary>
    /// Whether the window is maximized.
    /// </summary>
    private bool IsMaximized => OperatingSystem.IsMacOS() ? _restored is not null : window.Maximized;

    /// <summary>
    /// Starts the drag that <paramref name="text"/> describes: two whole numbers of CSS pixels, the point on the
    /// screen, and then the names of the edges that the drag moves, none for the whole window.
    /// </summary>
    public void StartDrag(string text) {
        _dragStart = Bounds;
        _pointerStart = ScreenPoint(text);
        _edges = text.Split(_separator).Skip(_pointParts).Select(Enum.Parse<WindowEdges>)
            .Aggregate(WindowEdges.None, static (edges, edge) => edges | edge);
    }

    /// <summary>
    /// Moves the edges of the drag, or the whole window, by the distance from the point where the drag started to the
    /// point on the screen in <paramref name="text"/>. Leaves a maximized window as it is. On Windows the window's
    /// place counts in device pixels and the page's points in CSS pixels, so the distance grows by the scale of the
    /// window's screen there.
    /// </summary>
    public void DragTo(string text) {
        if (IsMaximized) {
            return;
        }

        Point pointer = ScreenPoint(text);
        double scale = OperatingSystem.IsWindows() ? window.ScreenDpi / _standardDpi : 1;
        Size distance = new((int)Math.Round((pointer.X - _pointerStart.X) * scale),
            (int)Math.Round((pointer.Y - _pointerStart.Y) * scale));

        if (_edges == WindowEdges.None) {
            window.Location = _dragStart.Location + distance;
        } else {
            Bounds = Resized(distance);
        }
    }

    /// <summary>
    /// Maximizes the window over the part of its screen that the system leaves to windows, or restores it.
    /// </summary>
    public void ToggleMaximized() {
        if (IsMaximized) {
            Restore();
        } else {
            Maximize();
        }
    }

    /// <summary>
    /// The point on the screen in the first two parts of <paramref name="text"/>.
    /// </summary>
    private static Point ScreenPoint(string text) {
        int[] coordinates = [.. text.Split(_separator).Take(_pointParts).Select(static coordinate =>
            int.Parse(coordinate, CultureInfo.InvariantCulture))];
        return new(coordinates[0], coordinates[1]);
    }

    /// <summary>
    /// The place and the size of the window once the edges of the drag moved by <paramref name="distance"/>, where no
    /// edge comes closer to the opposite one than the least size of the window.
    /// </summary>
    private Rectangle Resized(Size distance) {
        int left = _edges.HasFlag(WindowEdges.Left)
            ? Math.Min(_dragStart.Left + distance.Width, _dragStart.Right - window.MinWidth) : _dragStart.Left;
        int top = _edges.HasFlag(WindowEdges.Top)
            ? Math.Min(_dragStart.Top + distance.Height, _dragStart.Bottom - window.MinHeight) : _dragStart.Top;
        int right = _edges.HasFlag(WindowEdges.Right)
            ? Math.Max(_dragStart.Right + distance.Width, _dragStart.Left + window.MinWidth) : _dragStart.Right;
        int bottom = _edges.HasFlag(WindowEdges.Bottom)
            ? Math.Max(_dragStart.Bottom + distance.Height, _dragStart.Top + window.MinHeight) : _dragStart.Bottom;
        return Rectangle.FromLTRB(left, top, right, bottom);
    }

    /// <summary>
    /// Maximizes the window. On Windows a frameless window covers the taskbar when it is maximized, so its greatest
    /// size is first set to that of the part of its screen that the system leaves to windows.
    /// </summary>
    private void Maximize() {
        if (OperatingSystem.IsWindows()) {
            SetMaxSize(Screen().WorkArea.Size);
        }

        if (OperatingSystem.IsMacOS()) {
            _restored = Bounds;
        }

        window.Maximized = true;
    }

    /// <summary>
    /// Returns the window to the place and the size it had before it was maximized.
    /// </summary>
    private void Restore() {
        if (_restored is Rectangle restored) {
            _restored = null;
            Bounds = restored;
            return;
        }

        window.Maximized = false;

        if (OperatingSystem.IsWindows()) {
            SetMaxSize(new(int.MaxValue, int.MaxValue));
        }
    }

    /// <summary>
    /// Sets the greatest size of the window through its two parts, because Photino compares a new
    /// <see cref="PhotinoWindow.MaxSize"/> with the parts and does not change them.
    /// </summary>
    private void SetMaxSize(Size size) {
        window.MaxWidth = size.Width;
        window.MaxHeight = size.Height;
    }

    /// <summary>
    /// The screen that shows the largest part of the window.
    /// </summary>
    private Monitor Screen() => window.Monitors.MaxBy(monitor => {
        Rectangle shown = Rectangle.Intersect(monitor.MonitorArea, Bounds);
        return shown.Width * shown.Height;
    });
}