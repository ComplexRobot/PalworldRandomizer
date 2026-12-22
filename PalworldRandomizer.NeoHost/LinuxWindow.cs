using System.Runtime.CompilerServices;
using System.Runtime.InteropServices;

namespace PalworldRandomizer.NeoHost;

/// <summary>
/// What the window of GTK 4 needs beside NeoAstra on Linux.
/// </summary>
internal static unsafe partial class LinuxWindow {
    /// <summary>
    /// The library of the object system of GTK.
    /// </summary>
    private const string _objects = "libgobject-2.0.so.0";

    /// <summary>
    /// The signal of a window that opens GTK's debugger.
    /// </summary>
    private const string _debug = "enable-debugging";

    /// <summary>
    /// Keeps the keys of GTK's own debugger from opening it over <paramref name="window"/>.
    /// </summary>
    public static void TurnOffDebugger(nint window) {
        delegate* unmanaged[Cdecl]<nint, int, nint, int> handler = &Refuse;
        _ = g_signal_connect_data(window, _debug, (nint)handler, 0, 0, 0);
    }

    /// <summary>
    /// Ends the request to debug before GTK takes it.
    /// </summary>
    [UnmanagedCallersOnly(CallConvs = [typeof(CallConvCdecl)])]
    private static int Refuse(nint window, int toggle, nint data) {
        g_signal_stop_emission_by_name(window, _debug);
        return 1;
    }

    /// <summary>
    /// Has a function called for a signal of an object.
    /// </summary>
    [LibraryImport(_objects, StringMarshalling = StringMarshalling.Utf8)]
    private static partial nuint g_signal_connect_data(nint target, string signal, nint handler, nint data,
        nint destroy, int flags);

    /// <summary>
    /// Keeps the handlers that follow from getting the signal.
    /// </summary>
    [LibraryImport(_objects, StringMarshalling = StringMarshalling.Utf8)]
    private static partial void g_signal_stop_emission_by_name(nint target, string signal);
}
