// The splash of the desktop host on GTK 4, or on GTK 3 in the build with the tag gtk3.
#include <gtk/gtk.h>

extern void webProcessEnded(void);

static GtkWidget *splash;
static GtkWidget *web_view;

// Keeps GTK from opening its inspector, which it does by keys of its own, Control+Shift+I and Control+Shift+D.
static gboolean keep_inspector_closed(GtkWindow *window) {
    g_signal_stop_emission_by_name(window, "enable-debugging");
    return TRUE;
}

// Lays the picture over the content of the window, and gives the window its title, which Wails sets on none without a
// title bar.
void cover(void *window, const char *title, const void *picture, int size) {
    GtkWidget *overlay = gtk_overlay_new();
    GtkCssProvider *provider = gtk_css_provider_new();
    const char *style = ".splash { background-color: #121212; }";
    gtk_window_set_title(GTK_WINDOW(window), title);
#if GTK_MAJOR_VERSION >= 4
    GtkWidget *content = g_object_ref(gtk_window_get_child(GTK_WINDOW(window)));
    web_view = gtk_widget_get_last_child(content);
#else
    GtkWidget *content = g_object_ref(gtk_bin_get_child(GTK_BIN(window)));
    GList *children = gtk_container_get_children(GTK_CONTAINER(content));
    web_view = g_list_last(children)->data;
    g_list_free(children);
#endif
    g_signal_connect(window, "enable-debugging", G_CALLBACK(keep_inspector_closed), NULL);
    g_signal_connect_swapped(web_view, "web-process-terminated", G_CALLBACK(webProcessEnded), NULL);

    if (picture == NULL) {
        return;
    }

#if GTK_MAJOR_VERSION >= 4
    GBytes *bytes = g_bytes_new_static(picture, size);
    splash = gtk_picture_new_for_paintable(GDK_PAINTABLE(gdk_texture_new_from_bytes(bytes, NULL)));
    gtk_picture_set_content_fit(GTK_PICTURE(splash), GTK_CONTENT_FIT_SCALE_DOWN);
    gtk_css_provider_load_from_string(provider, style);
    gtk_style_context_add_provider_for_display(gdk_display_get_default(), GTK_STYLE_PROVIDER(provider),
        GTK_STYLE_PROVIDER_PRIORITY_APPLICATION);
    gtk_widget_add_css_class(splash, "splash");
    gtk_window_set_child(GTK_WINDOW(window), NULL);
    gtk_overlay_set_child(GTK_OVERLAY(overlay), content);
    gtk_overlay_add_overlay(GTK_OVERLAY(overlay), splash);
    gtk_window_set_child(GTK_WINDOW(window), overlay);
#else
    GInputStream *stream = g_memory_input_stream_new_from_data(picture, size, NULL);
    splash = gtk_image_new_from_pixbuf(gdk_pixbuf_new_from_stream(stream, NULL, NULL));
    gtk_css_provider_load_from_data(provider, style, -1, NULL);
    gtk_style_context_add_provider(gtk_widget_get_style_context(splash), GTK_STYLE_PROVIDER(provider),
        GTK_STYLE_PROVIDER_PRIORITY_APPLICATION);
    gtk_style_context_add_class(gtk_widget_get_style_context(splash), "splash");
    gtk_container_remove(GTK_CONTAINER(window), content);
    gtk_container_add(GTK_CONTAINER(overlay), content);
    gtk_overlay_add_overlay(GTK_OVERLAY(overlay), splash);
    gtk_container_add(GTK_CONTAINER(window), overlay);
    gtk_widget_show_all(overlay);
#endif
}

// Takes the picture away, if it still lies there, and gives the web view the keys.
void uncover(void) {
    if (splash != NULL) {
#if GTK_MAJOR_VERSION >= 4
        gtk_overlay_remove_overlay(GTK_OVERLAY(gtk_widget_get_parent(splash)), splash);
#else
        gtk_widget_destroy(splash);
#endif
        splash = NULL;
    }

    gtk_widget_grab_focus(web_view);
}
