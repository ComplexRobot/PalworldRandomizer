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
    /// The web view.
    /// </summary>
    private static nint _view;

    /// <summary>
    /// Whether a drag took the release of the last press on the web view.
    /// </summary>
    private static bool _isReleaseLost;

    /// <summary>
    /// Has <paramref name="view"/> take each press on <paramref name="window"/> after a drag. The window manager takes
    /// the release that ends the drag, and the web view otherwise takes the next press for a second button.
    /// </summary>
    public static void WatchPresses(nint window, nint view) {
        _view = view;
        nint watcher = gtk_event_controller_legacy_new();
        gtk_event_controller_set_propagation_phase(watcher, 1);
        delegate* unmanaged[Cdecl]<nint, nint, nint, int> handler = &TakePress;
        _ = g_signal_connect_data(watcher, "event", (nint)handler, 0, 0, 0);
        gtk_widget_add_controller(window, watcher);
    }

    /// <summary>
    /// Notes that a drag started.
    /// </summary>
    public static void LoseRelease() => _isReleaseLost = true;

    /// <summary>
    /// Ends the press before a new one reaches the web view, and lets the event pass.
    /// </summary>
    [UnmanagedCallersOnly(CallConvs = [typeof(CallConvCdecl)])]
    private static int TakePress(nint watcher, nint value, nint data) {
        if (_isReleaseLost && gdk_event_get_event_type(value) == 2) {
            _isReleaseLost = false;
            EndPress();
        }

        return 0;
    }

    /// <summary>
    /// Has the web view forget the press that it still waits to be released.
    /// </summary>
    private static void EndPress() {
        nint controllers = gtk_widget_observe_controllers(_view);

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
    /// Makes a controller that sees each event.
    /// </summary>
    [LibraryImport(_gtk)]
    private static partial nint gtk_event_controller_legacy_new();

    /// <summary>
    /// Sets when a controller sees the events, 1 for before the widgets inside.
    /// </summary>
    [LibraryImport(_gtk)]
    private static partial void gtk_event_controller_set_propagation_phase(nint controller, int phase);

    /// <summary>
    /// Gives a widget a controller.
    /// </summary>
    [LibraryImport(_gtk)]
    private static partial void gtk_widget_add_controller(nint widget, nint controller);

    /// <summary>
    /// The kind of an event, 2 for the press of a button.
    /// </summary>
    [LibraryImport(_gtk)]
    private static partial int gdk_event_get_event_type(nint value);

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
