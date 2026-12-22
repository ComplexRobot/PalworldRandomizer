using System.Runtime.CompilerServices;
using System.Runtime.InteropServices;
using NeoAstra;

namespace PalworldRandomizer.NeoHost;

/// <summary>
/// What the window of GTK 4 needs beside NeoAstra on Linux.
/// </summary>
internal static unsafe partial class LinuxWindow {
    /// <summary>
    /// The library of GTK.
    /// </summary>
    private const string _gtk = "libgtk-4.so.1";

    /// <summary>
    /// The library of the object system of GTK.
    /// </summary>
    private const string _objects = "libgobject-2.0.so.0";

    /// <summary>
    /// The signal of a window that opens GTK's debugger.
    /// </summary>
    private const string _debug = "enable-debugging";

    /// <summary>
    /// The width of the page's handles at the edges, in CSS pixels.
    /// </summary>
    private const double _border = 5;

    /// <summary>
    /// The width and the height of the move area and of each of the three window buttons on its right, in CSS pixels.
    /// </summary>
    private const double _size = 46;

    /// <summary>
    /// The window whose drags start at the press.
    /// </summary>
    private static NeoWindow? _window;

    /// <summary>
    /// The window of GTK.
    /// </summary>
    private static nint _handle;

    /// <summary>
    /// Keeps the keys of GTK's own debugger from opening it over the window with <paramref name="handle"/>.
    /// </summary>
    public static void TurnOffDebugger(nint handle) {
        delegate* unmanaged[Cdecl]<nint, int, nint, int> handler = &Refuse;
        _ = g_signal_connect_data(handle, _debug, (nint)handler, 0, 0, 0);
    }

    /// <summary>
    /// Starts each drag of <paramref name="window"/> at its press, of which the web view learns nothing. The window
    /// manager takes the release that ends a drag, and a web view that saw the press waits for it.
    /// </summary>
    public static void TakePresses(NeoWindow window, nint handle) {
        _window = window;
        _handle = handle;
        nint watcher = gtk_event_controller_legacy_new();
        gtk_event_controller_set_propagation_phase(watcher, 1);
        delegate* unmanaged[Cdecl]<nint, nint, nint, int> handler = &TakePress;
        _ = g_signal_connect_data(watcher, "event", (nint)handler, 0, 0, 0);
        gtk_widget_add_controller(handle, watcher);
    }

    /// <summary>
    /// Starts a drag for a press of the left button at an edge or on the move area, and lets each other event pass.
    /// </summary>
    [UnmanagedCallersOnly(CallConvs = [typeof(CallConvCdecl)])]
    private static int TakePress(nint watcher, nint value, nint data) {
        if (_window is not { } window || gdk_event_get_event_type(value) != 2 || gdk_button_event_get_button(value) != 1
            || gdk_event_get_position(value, out double left, out double top) == 0) {
            return 0;
        }

        double fromRight = gtk_widget_get_width(_handle) - left;
        double fromBottom = gtk_widget_get_height(_handle) - top;
        NeoWindowResizeEdge? edge = window.State == NeoWindowState.Maximized ? null
            : (left < _border, top < _border, fromRight <= _border, fromBottom <= _border) switch {
                (true, true, _, _) => NeoWindowResizeEdge.TopLeft,
                (_, true, true, _) => NeoWindowResizeEdge.TopRight,
                (true, _, _, true) => NeoWindowResizeEdge.BottomLeft,
                (_, _, true, true) => NeoWindowResizeEdge.BottomRight,
                (true, _, _, _) => NeoWindowResizeEdge.Left,
                (_, true, _, _) => NeoWindowResizeEdge.Top,
                (_, _, true, _) => NeoWindowResizeEdge.Right,
                (_, _, _, true) => NeoWindowResizeEdge.Bottom,
                _ => null,
            };

        try {
            if (edge is { } pressed) {
                window.BeginResize(pressed);
                return 1;
            }

            if (top < _size && fromRight > 3 * _size && fromRight <= 4 * _size) {
                window.BeginDrag();
                return 1;
            }
        } catch (InvalidOperationException error) {
            Console.WriteLine($"Drag not started: {error.Message}");
        }

        return 0;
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
    /// The width of a widget.
    /// </summary>
    [LibraryImport(_gtk)]
    private static partial int gtk_widget_get_width(nint widget);

    /// <summary>
    /// The height of a widget.
    /// </summary>
    [LibraryImport(_gtk)]
    private static partial int gtk_widget_get_height(nint widget);

    /// <summary>
    /// The kind of an event, 2 for the press of a button.
    /// </summary>
    [LibraryImport(_gtk)]
    private static partial int gdk_event_get_event_type(nint value);

    /// <summary>
    /// The button of an event, 1 for the left one.
    /// </summary>
    [LibraryImport(_gtk)]
    private static partial uint gdk_button_event_get_button(nint value);

    /// <summary>
    /// Gives the place of an event in its window, and whether it has one.
    /// </summary>
    [LibraryImport(_gtk)]
    private static partial int gdk_event_get_position(nint value, out double left, out double top);
}
