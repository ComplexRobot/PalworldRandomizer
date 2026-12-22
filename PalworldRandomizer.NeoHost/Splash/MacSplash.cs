using System.Runtime.InteropServices;
using NeoAstra;

namespace PalworldRandomizer.NeoHost.Splash;

/// <summary>
/// The splash on macOS: an image view over the content of the window.
/// </summary>
internal sealed partial class MacSplash : ISplash {
    /// <summary>
    /// The library of the runtime of Objective-C.
    /// </summary>
    private const string _runtime = "/usr/lib/libobjc.A.dylib";

    /// <summary>
    /// The content of the window.
    /// </summary>
    private nint _content;

    /// <summary>
    /// The image view.
    /// </summary>
    private nint _view;

    /// <inheritdoc/>
    public unsafe void Draw(NeoWindow window) {
        nint handle = window.GetNativeHandle(NeoNativeHandleKind.CocoaNSWindow).Value;
        byte[] file = SplashPicture.Read("splash.png");
        nint data;

        fixed (byte* start = file) {
            data = Send(FindClass("NSData"), FindSelector("dataWithBytes:length:"), (nint)start, file.Length);
        }

        nint image = Send(Send(FindClass("NSImage"), FindSelector("alloc")), FindSelector("initWithData:"), data);
        _content = Send(handle, FindSelector("contentView"));
        _view = Send(FindClass("NSImageView"), FindSelector("imageViewWithImage:"), image);
        _ = Send(_view, FindSelector("retain"));
        NeoSize size = window.ClientSize;
        SendFrame(_view, FindSelector("setFrame:"), new(0, 0, size.Width, size.Height));
        _ = Send(_view, FindSelector("setImageScaling:"), 2);
        _ = Send(_view, FindSelector("setAutoresizingMask:"), 2 | 16);
        _ = Send(_content, FindSelector("addSubview:"), _view);
    }

    /// <inheritdoc/>
    public async Task WaitUntilShown() {
        _ = Send(_content, FindSelector("display"));
        _ = Send(FindClass("CATransaction"), FindSelector("flush"));
        await Task.Yield();
    }

    /// <inheritdoc/>
    public void Raise() => _ = Send(_content, FindSelector("addSubview:positioned:relativeTo:"), _view, 1, 0);

    /// <inheritdoc/>
    public void Remove() => _ = Send(_view, FindSelector("removeFromSuperview"));

    /// <summary>
    /// The class with <paramref name="name"/>.
    /// </summary>
    [LibraryImport(_runtime, EntryPoint = "objc_getClass", StringMarshalling = StringMarshalling.Utf8)]
    private static partial nint FindClass(string name);

    /// <summary>
    /// The selector with <paramref name="name"/>.
    /// </summary>
    [LibraryImport(_runtime, EntryPoint = "sel_registerName", StringMarshalling = StringMarshalling.Utf8)]
    private static partial nint FindSelector(string name);

    /// <summary>
    /// Sends <paramref name="receiver"/> the message <paramref name="selector"/> and returns its answer.
    /// </summary>
    [LibraryImport(_runtime, EntryPoint = "objc_msgSend")]
    private static partial nint Send(nint receiver, nint selector);

    /// <summary>
    /// Sends the message with one argument.
    /// </summary>
    [LibraryImport(_runtime, EntryPoint = "objc_msgSend")]
    private static partial nint Send(nint receiver, nint selector, nint argument);

    /// <summary>
    /// Sends the message with two arguments.
    /// </summary>
    [LibraryImport(_runtime, EntryPoint = "objc_msgSend")]
    private static partial nint Send(nint receiver, nint selector, nint first, nint second);

    /// <summary>
    /// Sends the message with three arguments.
    /// </summary>
    [LibraryImport(_runtime, EntryPoint = "objc_msgSend")]
    private static partial nint Send(nint receiver, nint selector, nint first, nint second, nint third);

    /// <summary>
    /// Sends the message with a place and a size.
    /// </summary>
    [LibraryImport(_runtime, EntryPoint = "objc_msgSend")]
    private static partial void SendFrame(nint receiver, nint selector, Frame frame);

    /// <summary>
    /// A place and a size as AppKit takes them.
    /// </summary>
    /// <param name="X">The left edge.</param>
    /// <param name="Y">The lower edge.</param>
    /// <param name="Width">The width.</param>
    /// <param name="Height">The height.</param>
    private readonly record struct Frame(double X, double Y, double Width, double Height);
}
