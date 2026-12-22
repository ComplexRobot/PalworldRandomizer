using System.Runtime.InteropServices;

namespace PalworldRandomizer.WebWindow;

/// <summary>
/// Gives the keys to the web view of the window on macOS, which Photino leaves to the window itself, so that no key
/// would reach the page before the first click into it. Calls AppKit through the runtime of Objective-C.
/// </summary>
internal static partial class MacWebView {
    /// <summary>
    /// The library of the runtime of Objective-C.
    /// </summary>
    private const string _runtime = "/usr/lib/libobjc.A.dylib";

    /// <summary>
    /// Makes the web view, the only view in the content of the app's only window, the one that takes the keys. Is
    /// called on the thread of the window once the window is open.
    /// </summary>
    public static void TakeKeys() {
        nint app = Send(FindClass("NSApplication"), FindSelector("sharedApplication"));
        nint window = Send(Send(app, FindSelector("windows")), FindSelector("firstObject"));
        nint views = Send(Send(window, FindSelector("contentView")), FindSelector("subviews"));
        _ = Send(window, FindSelector("makeFirstResponder:"), Send(views, FindSelector("firstObject")));
    }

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
    /// Sends <paramref name="receiver"/> the message <paramref name="selector"/> with <paramref name="argument"/> and
    /// returns its answer.
    /// </summary>
    [LibraryImport(_runtime, EntryPoint = "objc_msgSend")]
    private static partial nint Send(nint receiver, nint selector, nint argument);
}