using System.Runtime.CompilerServices;
using System.Runtime.InteropServices;

namespace PalworldRandomizer.NeoHost;

/// <summary>
/// What the window and the web view of GTK 4 need beside NeoAstra on Linux.
/// </summary>
internal static unsafe partial class LinuxView {
    /// <summary>
    /// The library of GTK.
    /// </summary>
    private const string _gtk = "libgtk-4.so.1";

    /// <summary>
    /// The library of the object system of GTK.
    /// </summary>
    private const string _objects = "libgobject-2.0.so.0";

    /// <summary>
    /// Keeps the keys of GTK's own debugger from opening it over <paramref name="window"/>.
    /// </summary>
    public static void TurnOffDebugger(nint window) {
        delegate* unmanaged[Cdecl]<nint, int, nint, int> handler = &Refuse;
        _ = g_signal_connect_data(window, "enable-debugging", (nint)handler, 0, 0, 0);
    }

    /// <summary>
    /// Ends the press that <paramref name="view"/> still waits to be released, because the window manager took the
    /// release with the drag.
    /// </summary>
    public static void EndPress(nint view) {
        nint controllers = gtk_widget_observe_controllers(view);

        for (uint index = 0; index < g_list_model_get_n_items(controllers); index++) {
            nint controller = g_list_model_get_item(controllers, index);
            gtk_event_controller_reset(controller);
            g_object_unref(controller);
        }

        g_object_unref(controllers);
    }

    /// <summary>
    /// Answers that the request to debug is done.
    /// </summary>
    [UnmanagedCallersOnly(CallConvs = [typeof(CallConvCdecl)])]
    private static int Refuse(nint window, int toggle, nint data) => 1;

    /// <summary>
    /// Has a function called for a signal of an object.
    /// </summary>
    [LibraryImport(_objects, StringMarshalling = StringMarshalling.Utf8)]
    private static partial nuint g_signal_connect_data(nint target, string signal, nint handler, nint data,
        nint destroy, int flags);

    /// <summary>
    /// Gives up a reference to an object.
    /// </summary>
    [LibraryImport(_objects)]
    private static partial void g_object_unref(nint target);

    /// <summary>
    /// The list of the controllers of a widget.
    /// </summary>
    [LibraryImport(_gtk)]
    private static partial nint gtk_widget_observe_controllers(nint widget);

    /// <summary>
    /// Has a controller forget what it waits for.
    /// </summary>
    [LibraryImport(_gtk)]
    private static partial void gtk_event_controller_reset(nint controller);

    /// <summary>
    /// The number of objects in a list.
    /// </summary>
    [LibraryImport("libgio-2.0.so.0")]
    private static partial uint g_list_model_get_n_items(nint list);

    /// <summary>
    /// The object at a place in a list.
    /// </summary>
    [LibraryImport("libgio-2.0.so.0")]
    private static partial nint g_list_model_get_item(nint list, uint index);
}
