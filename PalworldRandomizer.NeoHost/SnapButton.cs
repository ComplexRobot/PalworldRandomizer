using System.Runtime.CompilerServices;
using System.Runtime.InteropServices;
using NeoAstra;

namespace PalworldRandomizer.NeoHost;

/// <summary>
/// A window without a picture over the maximize button that the page draws. Windows opens the snap layouts over the
/// window that answers its hit test with the maximize button, and the web view answers all of its own.
/// </summary>
internal static unsafe partial class SnapButton {
    /// <summary>
    /// The class of the window.
    /// </summary>
    private const string _className = "PalworldRandomizerMaximizeButton";

    /// <summary>
    /// The width and the height of each window button of the page, the second of which from the right maximizes, in CSS
    /// pixels.
    /// </summary>
    private const double _size = 46;

    /// <summary>
    /// The library of the windows.
    /// </summary>
    private const string _user = "user32.dll";

    /// <summary>
    /// Opens the window over the button of <paramref name="window"/> and keeps it there.
    /// </summary>
    public static void Open(NeoWindow window) {
        fixed (char* name = _className) {
            WindowClass value = new() { Procedure = &Answer, ClassName = name };
            _ = RegisterClassW(&value);
        }

        nint parent = window.GetNativeHandle(NeoNativeHandleKind.Win32Hwnd).Value;
        nint button = CreateWindow(0, _className, null, 0x54000000, 0, 0, 0, 0, parent, 0, 0, 0);
        Follow(window, parent, button);
        window.ClientSizeChanged += (_, _) => Follow(window, parent, button);
        window.ScaleFactorChanged += (_, _) => Follow(window, parent, button);
    }

    /// <summary>
    /// Moves the window to the place of the button.
    /// </summary>
    private static void Follow(NeoWindow window, nint parent, nint button) {
        int size = (int)Math.Round(_size * window.ScaleFactor);
        _ = GetClientRect(parent, out Area area);
        _ = SetWindowPos(button, 0, area.Right - (2 * size), 0, size, size, 0x10);
    }

    /// <summary>
    /// Answers the messages of the window: it is the maximize button, and a click on it maximizes or restores.
    /// </summary>
    [UnmanagedCallersOnly(CallConvs = [typeof(CallConvStdcall)])]
    private static nint Answer(nint button, uint message, nint first, nint second) {
        switch (message) {
            case 0x84:
                return 9;
            case 0xA1:
                return 0;
            case 0xA2:
                nint parent = GetParent(button);
                _ = PostMessageW(parent, 0x112, IsZoomed(parent) != 0 ? 0xF120 : 0xF030, 0);
                return 0;
            default:
                return DefWindowProcW(button, message, first, second);
        }
    }

    /// <summary>
    /// Registers a class of windows.
    /// </summary>
    [LibraryImport(_user)]
    private static partial ushort RegisterClassW(WindowClass* value);

    /// <summary>
    /// Opens a window.
    /// </summary>
    [LibraryImport(_user, EntryPoint = "CreateWindowExW", StringMarshalling = StringMarshalling.Utf16)]
    private static partial nint CreateWindow(uint extendedStyle, string className, string? title, uint style, int left,
        int top, int width, int height, nint parent, nint menu, nint instance, nint parameter);

    /// <summary>
    /// Gives the area of a window without its frame.
    /// </summary>
    [LibraryImport(_user)]
    private static partial int GetClientRect(nint window, out Area area);

    /// <summary>
    /// Moves a window, here to the top of its siblings.
    /// </summary>
    [LibraryImport(_user)]
    private static partial int SetWindowPos(nint window, nint after, int left, int top, int width, int height,
        uint flags);

    /// <summary>
    /// The window that holds another.
    /// </summary>
    [LibraryImport(_user)]
    private static partial nint GetParent(nint window);

    /// <summary>
    /// Whether a window is maximized.
    /// </summary>
    [LibraryImport(_user)]
    private static partial int IsZoomed(nint window);

    /// <summary>
    /// Leaves a message for a window.
    /// </summary>
    [LibraryImport(_user)]
    private static partial int PostMessageW(nint window, uint message, nint first, nint second);

    /// <summary>
    /// Answers a message as Windows does.
    /// </summary>
    [LibraryImport(_user)]
    private static partial nint DefWindowProcW(nint window, uint message, nint first, nint second);

    /// <summary>
    /// The edges of an area.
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

    /// <summary>
    /// A class of windows, as Windows takes it.
    /// </summary>
    [StructLayout(LayoutKind.Sequential)]
    private struct WindowClass {
        /// <summary>
        /// The styles.
        /// </summary>
        public uint Style;

        /// <summary>
        /// The function that answers the messages.
        /// </summary>
        public delegate* unmanaged[Stdcall]<nint, uint, nint, nint, nint> Procedure;

        /// <summary>
        /// The bytes kept for the class.
        /// </summary>
        public int ClassBytes;

        /// <summary>
        /// The bytes kept for each window.
        /// </summary>
        public int WindowBytes;

        /// <summary>
        /// The module.
        /// </summary>
        public nint Instance;

        /// <summary>
        /// The icon.
        /// </summary>
        public nint Icon;

        /// <summary>
        /// The cursor.
        /// </summary>
        public nint Cursor;

        /// <summary>
        /// The brush of the background.
        /// </summary>
        public nint Background;

        /// <summary>
        /// The name of the menu.
        /// </summary>
        public char* MenuName;

        /// <summary>
        /// The name of the class.
        /// </summary>
        public char* ClassName;
    }
}
