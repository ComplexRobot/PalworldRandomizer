using System.Runtime.InteropServices;

namespace PalworldRandomizer.PhotinoWasm;

/// <summary>
/// Shows an icon file as the app's icon in the Dock of macOS, where a window without a frame shows no icon and the
/// executable, which is not an app bundle, has none of its own. Sends the messages of AppKit through the Objective-C
/// runtime.
/// </summary>
internal static partial class MacDockIcon {
    /// <summary>
    /// The Objective-C runtime of macOS.
    /// </summary>
    private const string _runtime = "/usr/lib/libobjc.A.dylib";

    /// <summary>
    /// Shows the image in the file at <paramref name="iconFile"/> as the app's icon. Needs the app's
    /// NSApplication, which Photino has made once its window exists.
    /// </summary>
    public static void Show(string iconFile) {
        nint application = Send(Class("NSApplication"), Selector("sharedApplication"));
        nint path = Send(Class("NSString"), Selector("stringWithUTF8String:"), iconFile);
        nint image = Send(Send(Class("NSImage"), Selector("alloc")), Selector("initWithContentsOfFile:"), path);
        _ = Send(application, Selector("setApplicationIconImage:"), image);
    }

    /// <summary>
    /// The Objective-C class with the name.
    /// </summary>
    [LibraryImport(_runtime, EntryPoint = "objc_getClass", StringMarshalling = StringMarshalling.Utf8)]
    private static partial nint Class(string name);

    /// <summary>
    /// The selector of the method with the name.
    /// </summary>
    [LibraryImport(_runtime, EntryPoint = "sel_registerName", StringMarshalling = StringMarshalling.Utf8)]
    private static partial nint Selector(string name);

    /// <summary>
    /// Sends the message of the selector without arguments to the receiver and returns its result.
    /// </summary>
    [LibraryImport(_runtime, EntryPoint = "objc_msgSend")]
    private static partial nint Send(nint receiver, nint selector);

    /// <summary>
    /// Sends the message of the selector with one object to the receiver and returns its result.
    /// </summary>
    [LibraryImport(_runtime, EntryPoint = "objc_msgSend")]
    private static partial nint Send(nint receiver, nint selector, nint argument);

    /// <summary>
    /// Sends the message of the selector with one C string to the receiver and returns its result.
    /// </summary>
    [LibraryImport(_runtime, EntryPoint = "objc_msgSend", StringMarshalling = StringMarshalling.Utf8)]
    private static partial nint Send(nint receiver, nint selector, string argument);
}