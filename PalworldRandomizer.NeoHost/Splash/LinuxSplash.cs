using System.Runtime.CompilerServices;
using System.Runtime.InteropServices;
using NeoAstra;

namespace PalworldRandomizer.NeoHost.Splash;

/// <summary>
/// The splash on Linux: a picture of GTK 4 over the box that takes the web view, so that the web view never covers it.
/// </summary>
internal sealed unsafe partial class LinuxSplash : ISplash {
    /// <summary>
    /// The library of GTK.
    /// </summary>
    private const string _gtk = "libgtk-4.so.1";

    /// <summary>
    /// The library of the object system of GTK.
    /// </summary>
    private const string _objects = "libgobject-2.0.so.0";

    /// <summary>
    /// The longest wait for the first frame in milliseconds.
    /// </summary>
    private const int _frameLimit = 1000;

    /// <summary>
    /// Ends with the first frame.
    /// </summary>
    private static readonly TaskCompletionSource _firstFrame = new();

    /// <summary>
    /// The window.
    /// </summary>
    private nint _window;

    /// <summary>
    /// The container that lays the picture over the box.
    /// </summary>
    private nint _overlay;

    /// <summary>
    /// The box that takes the web view.
    /// </summary>
    private nint _box;

    /// <summary>
    /// The picture.
    /// </summary>
    private nint _picture;

    /// <inheritdoc/>
    public void Draw(NeoWindow window) {
        _window = window.GetNativeHandle(NeoNativeHandleKind.GtkWindow).Value;
        byte[] file = SplashPicture.Read("splash.png");
        nint bytes = g_bytes_new(file, (nuint)file.Length);
        nint texture = gdk_texture_new_from_bytes(bytes, 0);
        _picture = g_object_ref_sink(gtk_picture_new_for_paintable(texture));
        gtk_picture_set_content_fit(_picture, 3);
        gtk_widget_add_css_class(_picture, "splash");
        nint style = gtk_css_provider_new();
        gtk_css_provider_load_from_string(style, ".splash, window { background: #121212; }");
        gtk_style_context_add_provider_for_display(gdk_display_get_default(), style, 600);
        _overlay = gtk_overlay_new();
        _box = gtk_box_new(1, 0);
        gtk_overlay_set_child(_overlay, _box);
        gtk_overlay_add_overlay(_overlay, _picture);
        gtk_window_set_child(_window, _overlay);

        if (!Program.HasFault("early-view")) {
            gtk_widget_set_visible(_box, 0);
        }
    }

    /// <inheritdoc/>
    public NeoAstraHost Host(NeoWindow window) =>
        _box == 0 ? NeoAstraHost.FillWindow(window) : NeoAstraHost.FromGtkWidget(_box);

    /// <inheritdoc/>
    public Task WaitUntilShown() {
        nint clock = gtk_widget_get_frame_clock(_window);

        if (clock == 0) {
            return Task.CompletedTask;
        }

        delegate* unmanaged[Cdecl]<nint, nint, void> handler = &EndFrame;
        _ = g_signal_connect_data(clock, "after-paint", (nint)handler, 0, 0, 0);
        return Task.WhenAny(_firstFrame.Task, Task.Delay(_frameLimit));
    }

    /// <inheritdoc/>
    public void Raise() {
        if (_box != 0) {
            nint view = gtk_widget_get_first_child(_box);
            gtk_widget_set_hexpand(view, 1);
            gtk_widget_set_vexpand(view, 1);
        }
    }

    /// <summary>
    /// Lets the web view draw. GTK waits up to 500 ms for the first picture of a web view that it draws before the web
    /// process runs, and that process waits for an answer of the same thread.
    /// </summary>
    public void ShowView() {
        if (_box != 0) {
            gtk_widget_set_visible(_box, 1);
        }
    }

    /// <inheritdoc/>
    public void Remove() {
        if (_picture != 0) {
            gtk_overlay_remove_overlay(_overlay, _picture);
        }
    }

    /// <summary>
    /// Takes the end of a frame.
    /// </summary>
    [UnmanagedCallersOnly(CallConvs = [typeof(CallConvCdecl)])]
    private static void EndFrame(nint clock, nint data) => _firstFrame.TrySetResult();

    /// <summary>
    /// Makes a holder of a copy of the bytes.
    /// </summary>
    [LibraryImport("libglib-2.0.so.0")]
    private static partial nint g_bytes_new(byte[] data, nuint size);

    /// <summary>
    /// Takes the first reference to an object.
    /// </summary>
    [LibraryImport(_objects)]
    private static partial nint g_object_ref_sink(nint value);

    /// <summary>
    /// Connects a handler to a signal.
    /// </summary>
    [LibraryImport(_objects, StringMarshalling = StringMarshalling.Utf8)]
    private static partial ulong g_signal_connect_data(nint value, string signal, nint handler, nint data, nint notify,
        int flags);

    /// <summary>
    /// Reads a picture from the bytes of a file.
    /// </summary>
    [LibraryImport(_gtk)]
    private static partial nint gdk_texture_new_from_bytes(nint bytes, nint error);

    /// <summary>
    /// The display of the app.
    /// </summary>
    [LibraryImport(_gtk)]
    private static partial nint gdk_display_get_default();

    /// <summary>
    /// Makes a widget that shows a picture.
    /// </summary>
    [LibraryImport(_gtk)]
    private static partial nint gtk_picture_new_for_paintable(nint paintable);

    /// <summary>
    /// Sets how a picture fills its place.
    /// </summary>
    [LibraryImport(_gtk)]
    private static partial void gtk_picture_set_content_fit(nint picture, int fit);

    /// <summary>
    /// Gives a widget a class of the style sheet.
    /// </summary>
    [LibraryImport(_gtk, StringMarshalling = StringMarshalling.Utf8)]
    private static partial void gtk_widget_add_css_class(nint widget, string name);

    /// <summary>
    /// Makes a style sheet.
    /// </summary>
    [LibraryImport(_gtk)]
    private static partial nint gtk_css_provider_new();

    /// <summary>
    /// Reads a style sheet.
    /// </summary>
    [LibraryImport(_gtk, StringMarshalling = StringMarshalling.Utf8)]
    private static partial void gtk_css_provider_load_from_string(nint provider, string style);

    /// <summary>
    /// Applies a style sheet to a display.
    /// </summary>
    [LibraryImport(_gtk)]
    private static partial void gtk_style_context_add_provider_for_display(nint display, nint provider, uint priority);

    /// <summary>
    /// Sets the child of a window.
    /// </summary>
    [LibraryImport(_gtk)]
    private static partial void gtk_window_set_child(nint window, nint child);

    /// <summary>
    /// Makes a container that lays widgets over its child.
    /// </summary>
    [LibraryImport(_gtk)]
    private static partial nint gtk_overlay_new();

    /// <summary>
    /// Sets the widget below the others.
    /// </summary>
    [LibraryImport(_gtk)]
    private static partial void gtk_overlay_set_child(nint overlay, nint child);

    /// <summary>
    /// Makes a box.
    /// </summary>
    [LibraryImport(_gtk)]
    private static partial nint gtk_box_new(int orientation, int spacing);

    /// <summary>
    /// Shows or hides a widget.
    /// </summary>
    [LibraryImport(_gtk)]
    private static partial void gtk_widget_set_visible(nint widget, int visible);

    /// <summary>
    /// Lets a widget take the free width.
    /// </summary>
    [LibraryImport(_gtk)]
    private static partial void gtk_widget_set_hexpand(nint widget, int expand);

    /// <summary>
    /// Lets a widget take the free height.
    /// </summary>
    [LibraryImport(_gtk)]
    private static partial void gtk_widget_set_vexpand(nint widget, int expand);

    /// <summary>
    /// The clock that times the frames of a widget.
    /// </summary>
    [LibraryImport(_gtk)]
    private static partial nint gtk_widget_get_frame_clock(nint widget);

    /// <summary>
    /// The first widget in another.
    /// </summary>
    [LibraryImport(_gtk)]
    private static partial nint gtk_widget_get_first_child(nint widget);

    /// <summary>
    /// Lays a widget over the others.
    /// </summary>
    [LibraryImport(_gtk)]
    private static partial void gtk_overlay_add_overlay(nint overlay, nint widget);

    /// <summary>
    /// Takes a widget away from over the others.
    /// </summary>
    [LibraryImport(_gtk)]
    private static partial void gtk_overlay_remove_overlay(nint overlay, nint widget);
}
