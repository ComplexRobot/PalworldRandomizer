using System.Runtime.InteropServices;
using NeoAstra;

namespace PalworldRandomizer.NeoHost;

/// <summary>
/// Makes up for the way of the pointer between a press on the page and the start of the system's drag on Windows, which
/// counts from where the pointer is at its start.
/// </summary>
internal static partial class WindowsDrag {
    /// <summary>
    /// The library of the windows.
    /// </summary>
    private const string _user = "user32.dll";

    /// <summary>
    /// Moves <paramref name="window"/>, or its sides in <paramref name="edges"/>, by the way of the pointer since the
    /// press at the point <paramref name="left"/>, <paramref name="top"/> on the screen in CSS pixels.
    /// </summary>
    public static void CatchUp(NeoWindow window, int left, int top, string edges) {
        nint handle = window.GetNativeHandle(NeoNativeHandleKind.Win32Hwnd).Value;
        _ = GetCursorPos(out Place pointer);
        _ = GetWindowRect(handle, out Area area);
        int across = pointer.Left - (int)Math.Round(left * window.ScaleFactor);
        int down = pointer.Top - (int)Math.Round(top * window.ScaleFactor);
        bool isMove = edges.Length == 0;

        if (isMove || edges.Contains("Left")) {
            area.Left += across;
        }

        if (isMove || edges.Contains("Right")) {
            area.Right += across;
        }

        if (isMove || edges.Contains("Top")) {
            area.Top += down;
        }

        if (isMove || edges.Contains("Bottom")) {
            area.Bottom += down;
        }

        _ = SetWindowPos(handle, 0, area.Left, area.Top, area.Right - area.Left, area.Bottom - area.Top, 0x14);
    }

    /// <summary>
    /// Gives the place of the pointer on the screen.
    /// </summary>
    [LibraryImport(_user)]
    private static partial int GetCursorPos(out Place place);

    /// <summary>
    /// Gives the area of a window on the screen.
    /// </summary>
    [LibraryImport(_user)]
    private static partial int GetWindowRect(nint window, out Area area);

    /// <summary>
    /// Moves and resizes a window, here without a change of its order or the foreground.
    /// </summary>
    [LibraryImport(_user)]
    private static partial int SetWindowPos(nint window, nint after, int left, int top, int width, int height,
        uint flags);

    /// <summary>
    /// A point on the screen.
    /// </summary>
    [StructLayout(LayoutKind.Sequential)]
    private struct Place {
        /// <summary>
        /// The distance from the left.
        /// </summary>
        public int Left;

        /// <summary>
        /// The distance from the top.
        /// </summary>
        public int Top;
    }

    /// <summary>
    /// The edges of a window on the screen.
    /// </summary>
    [StructLayout(LayoutKind.Sequential)]
    private struct Area {
        /// <summary>
        /// The left edge.
        /// </summary>
        public int Left;

        /// <summary>
        /// The top edge.
        /// </summary>
        public int Top;

        /// <summary>
        /// The right edge.
        /// </summary>
        public int Right;

        /// <summary>
        /// The bottom edge.
        /// </summary>
        public int Bottom;
    }
}
