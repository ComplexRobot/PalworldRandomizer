using System.Runtime.InteropServices;
using NeoAstra;

namespace PalworldRandomizer.NeoHost.Splash;

/// <summary>
/// The splash on Windows: a static control over the whole window that shows the bitmap in its middle and fills the rest
/// with the color of its corner.
/// </summary>
internal sealed unsafe partial class WindowsSplash : ISplash {
    /// <summary>
    /// The size of the header of a bitmap file, before the header of its picture.
    /// </summary>
    private const int _fileHeader = 14;

    /// <summary>
    /// The place in the file of the offset of the pixels.
    /// </summary>
    private const int _pixelOffset = 10;

    /// <summary>
    /// A visible child that shows a bitmap in its middle and draws around its siblings.
    /// </summary>
    private const uint _style = 0x40000000 | 0x10000000 | 0x04000000 | 0x0E | 0x200;

    /// <summary>
    /// The control.
    /// </summary>
    private nint _control;

    /// <inheritdoc/>
    public void Draw(NeoWindow window) {
        byte[] file = SplashPicture.Read("splash.bmp");
        nint screen = GetDC(0);
        nint bitmap;

        fixed (byte* start = file) {
            byte* header = start + _fileHeader;
            bitmap = CreateDIBitmap(screen, header, 4, start + BitConverter.ToInt32(file, _pixelOffset), header, 0);
        }

        _ = ReleaseDC(0, screen);
        nint parent = window.GetNativeHandle(NeoNativeHandleKind.Win32Hwnd).Value;
        NeoSize size = window.ClientSize;
        _control = CreateWindow(0, "STATIC", null, _style, 0, 0, size.Width, size.Height, parent, 0, 0, 0);
        _ = SendMessage(_control, 0x172, 0, bitmap);
    }

    /// <inheritdoc/>
    public Task WaitUntilShown() {
        _ = UpdateWindow(_control);
        return Task.CompletedTask;
    }

    /// <inheritdoc/>
    public void Raise() => _ = SetWindowPos(_control, 0, 0, 0, 0, 0, 0x1 | 0x2 | 0x10);

    /// <inheritdoc/>
    public void Remove() => _ = DestroyWindow(_control);

    /// <summary>
    /// The drawing context of a window, or of the screen for 0.
    /// </summary>
    [LibraryImport("user32.dll")]
    private static partial nint GetDC(nint window);

    /// <summary>
    /// Gives a drawing context back.
    /// </summary>
    [LibraryImport("user32.dll")]
    private static partial int ReleaseDC(nint window, nint context);

    /// <summary>
    /// Makes a bitmap from the pixels of a file.
    /// </summary>
    [LibraryImport("gdi32.dll")]
    private static partial nint CreateDIBitmap(nint context, byte* header, uint start, byte* pixels, byte* info,
        uint usage);

    /// <summary>
    /// Makes a window.
    /// </summary>
    [LibraryImport("user32.dll", EntryPoint = "CreateWindowExW", StringMarshalling = StringMarshalling.Utf16)]
    private static partial nint CreateWindow(uint extendedStyle, string className, string? title, uint style, int left,
        int top, int width, int height, nint parent, nint menu, nint instance, nint parameter);

    /// <summary>
    /// Sends a message to a window.
    /// </summary>
    [LibraryImport("user32.dll", EntryPoint = "SendMessageW")]
    private static partial nint SendMessage(nint window, uint message, nint first, nint second);

    /// <summary>
    /// Lets a window draw at once.
    /// </summary>
    [LibraryImport("user32.dll")]
    private static partial int UpdateWindow(nint window);

    /// <summary>
    /// Changes the place, the size and the order of a window.
    /// </summary>
    [LibraryImport("user32.dll")]
    private static partial int SetWindowPos(nint window, nint after, int left, int top, int width, int height,
        uint flags);

    /// <summary>
    /// Ends a window.
    /// </summary>
    [LibraryImport("user32.dll")]
    private static partial int DestroyWindow(nint window);
}
