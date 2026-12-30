// The window of another program, from which the driver drags a file or a text. It takes an order on each line, "show
// <left> <top> <size> <address or text> <value>" and "hide", and tells when the window shows, "ready", and when a drag
// ended, "ended". It calls GTK by declarations of its own, so that it compiles without the headers.
#include <stdio.h>
#include <string.h>
#include <unistd.h>

typedef void *Object;

extern int gtk_init_check(int *count, char ***values);
extern Object gtk_window_new(int kind);
extern void gtk_window_move(Object window, int left, int top);
extern void gtk_window_resize(Object window, int width, int height);
extern void gtk_widget_show_all(Object widget);
extern void gtk_widget_hide(Object widget);
extern void gtk_drag_source_set(Object widget, int button, void *targets, int count, int actions);
extern void gtk_drag_source_add_text_targets(Object widget);
extern void gtk_drag_source_add_uri_targets(Object widget);
extern void gtk_drag_source_set_target_list(Object widget, void *list);
extern int gtk_selection_data_set_text(void *data, const char *text, int length);
extern int gtk_selection_data_set_uris(void *data, char **addresses);
extern unsigned long g_signal_connect_data(Object object, const char *signal, void *call, void *data, void *end,
    int flags);
extern unsigned long g_signal_add_emission_hook(unsigned signal, unsigned detail, void *call, void *data, void *end);
extern unsigned g_signal_lookup(const char *name, size_t type);
extern void *g_type_class_ref(size_t type);
extern Object g_value_get_object(const void *value);
extern unsigned g_idle_add(void *call, void *data);
extern size_t gtk_widget_get_type(void);
extern Object gtk_widget_get_window(Object widget);
extern void gdk_x11_window_set_frame_sync_enabled(Object window, int isOn);
extern void *gdk_atom_intern(const char *name, int isOld);
extern int gtk_selection_convert(Object widget, void *selection, void *target, unsigned time);
extern int gtk_selection_data_get_length(const void *data);
extern Object g_io_channel_unix_new(int file);
extern unsigned g_io_add_watch(Object channel, int condition, void *call, void *data);
extern void gtk_main(void);
extern void gtk_main_quit(void);

// The window, and what a drag from it offers.
static Object Window;
static char Kind[16], Value[4096];

// Hands the value to the program that takes the drop.
static void Fill(Object window, Object drag, void *data, unsigned info, unsigned time, void *user) {
    char *addresses[] = {Value, NULL};

    if (!strcmp(Kind, "text")) gtk_selection_data_set_text(data, Value, -1);
    else gtk_selection_data_set_uris(data, addresses);
}

// Tells that the window shows.
static int TellShown(Object window, void *event, void *user) {
    printf("ready\n");
    return 0;
}

// Asks the window manager for a selection of its own. It takes a drag over when it hears of the drag, and the X server
// hands it its events in their order, so its answer comes after that.
static int AskManager(void *user) {
    gtk_selection_convert(Window, gdk_atom_intern("WM_S0", 0), gdk_atom_intern("TIMESTAMP", 0), 0);
    return 0;
}

// Asks once GTK has told of the drag.
static void Begin(Object window, Object drag, void *user) { g_idle_add(AskManager, NULL); }

// Tells that the window manager answered.
static void TellTakenOver(Object window, void *data, unsigned time, void *user) {
    if (gtk_selection_data_get_length(data) > 0) printf("taken-over\n");
}

// Has no window wait for the report of Mutter that it drew a frame. Mutter can miss the first frame of a new window,
// and then the report and with it the drag never comes.
static int StopWaiting(void *hint, unsigned count, const void *values, void *user) {
    gdk_x11_window_set_frame_sync_enabled(gtk_widget_get_window(g_value_get_object(values)), 0);
    return 1;
}

// Tells that the drag ended.
static void TellEnded(Object window, Object drag, void *user) { printf("ended\n"); }

// Takes an order, and ends the program at the end of the orders.
static int TakeOrder(Object channel, int condition, void *user) {
    static char line[5000];
    int left, top, size;
    size_t length = 0;

    while (length < sizeof(line) - 1 && read(0, line + length, 1) == 1 && line[length] != '\n') length++;

    if (length == 0) {
        gtk_main_quit();
        return 0;
    }

    line[length] = 0;

    if (sscanf(line, "show %d %d %d %15s %4095[^\n]", &left, &top, &size, Kind, Value) != 5) {
        gtk_widget_hide(Window);
        return 1;
    }

    gtk_drag_source_set_target_list(Window, NULL);

    if (!strcmp(Kind, "text")) gtk_drag_source_add_text_targets(Window);
    else gtk_drag_source_add_uri_targets(Window);

    gtk_window_move(Window, left, top);
    gtk_window_resize(Window, size, size);
    gtk_widget_show_all(Window);
    return 1;
}

int main(int count, char **values) {
    setvbuf(stdout, NULL, _IOLBF, 0);

    if (!gtk_init_check(&count, &values)) return 1;

    g_type_class_ref(gtk_widget_get_type());
    g_signal_add_emission_hook(g_signal_lookup("realize", gtk_widget_get_type()), 0, StopWaiting, NULL, NULL);
    // A window without a frame, which no window manager places. The left button drags, and the drop copies.
    Window = gtk_window_new(1);
    gtk_drag_source_set(Window, 1 << 8, NULL, 0, 1 << 1);
    g_signal_connect_data(Window, "drag-data-get", Fill, NULL, NULL, 0);
    g_signal_connect_data(Window, "map-event", TellShown, NULL, NULL, 0);
    g_signal_connect_data(Window, "drag-begin", Begin, NULL, NULL, 0);
    g_signal_connect_data(Window, "selection-received", TellTakenOver, NULL, NULL, 0);
    g_signal_connect_data(Window, "drag-end", TellEnded, NULL, NULL, 0);
    // Watches for an order and for the end of the driver.
    g_io_add_watch(g_io_channel_unix_new(0), 1 | 16, TakeOrder, NULL);
    gtk_main();
    return 0;
}