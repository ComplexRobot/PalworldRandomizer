// The probe on Linux. LD_PRELOAD brings it into the released app, which stays as it is. It adds the script of the
// driver to the web view in a script world of its own, tells the driver each change of the windows of the app, runs
// scripts in the page and sends input. The keys go through XTEST, which the X server handles as those of its own
// keyboard. So does the pointer under xfwm4. Under Mutter, it goes through Mutter's interface for remote desktops,
// because Mutter knows of no button that XTEST presses in Xwayland, and so takes no drag of a window.
//
// It calls GTK, GLib and WebKitGTK, which the app has loaded, by declarations of its own, so that it compiles without
// their headers. The driver sets PROBE_SOCKET, the path of the socket where it listens, PROBE_SCRIPT, the path of the
// script, and PROBE_POINTER, xtest or mutter.
//
// The driver sends orders, each with a letter, a number and what it needs, and gets a line of JSON with the number:
//   E <number> <length> and a line break, then a script of that length: runs it in the script world of the probe
//   A <number> <length> and the same: runs it in the script world of the app
//   I <number> <steps>: sends the steps of input
//   S <number>: answers once the window manager and the app came to rest
//   C <number> <path>: selects the file in the open dialog
//   T <number> <name>: has the open dialog show the files of the type
//   B <number> <label>: clicks the button of the open message
//   M <number> and R <number>: minimizes the window, and brings it back
#define _GNU_SOURCE
#include <X11/Xatom.h>
#include <X11/Xlib.h>
#include <X11/Xutil.h>
#include <X11/extensions/XTest.h>
#include <dlfcn.h>
#include <pthread.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/un.h>
#include <time.h>
#include <unistd.h>

typedef void *Object;

typedef struct List {
    void *data;
    struct List *next;
} List;

extern Object webkit_web_view_get_user_content_manager(Object view);
extern Object webkit_user_script_new_for_world(const char *source, int frames, int time, const char *world,
    void *allowed, void *blocked);
extern void webkit_user_content_manager_add_script(Object manager, Object script);
extern void webkit_web_view_call_async_javascript_function(Object view, const char *body, ssize_t length,
    void *arguments, const char *world, const char *address, void *cancellable,
    void (*done)(Object, Object, void *), void *data);
extern Object webkit_web_view_call_async_javascript_function_finish(Object view, Object result, void **error);
extern char *jsc_value_to_string(Object value);
extern void g_object_unref(Object object);
extern void g_object_get(Object object, const char *name, ...);
extern void g_free(void *memory);
extern void g_error_free(void *error);
extern unsigned g_idle_add(int (*call)(void *), void *data);
extern unsigned g_timeout_add(unsigned milliseconds, int (*call)(void *), void *data);
extern void g_list_free(List *list);
extern int g_type_check_instance_is_a(void *instance, size_t type);
extern Object g_bus_get_sync(int bus, void *cancellable, void **error);
extern void *g_dbus_connection_call_sync(Object bus, const char *name, const char *path, const char *interface,
    const char *method, void *values, void *answer, int flags, int limit, void *cancellable, void **error);
extern void *g_variant_new(const char *format, ...);
extern void g_variant_get(void *value, const char *format, ...);
extern Object gtk_widget_get_toplevel(Object widget);
extern Object gtk_widget_get_window(Object widget);
extern int gtk_widget_get_mapped(Object widget);
extern int gtk_widget_is_sensitive(Object widget);
extern int gtk_widget_get_allocated_width(Object widget);
extern int gtk_widget_get_allocated_height(Object widget);
extern int gtk_widget_translate_coordinates(Object from, Object to, int left, int top, int *toLeft, int *toTop);
extern List *gtk_window_list_toplevels(void);
extern const char *gtk_window_get_title(Object window);
extern int gtk_window_get_window_type(Object window);
extern int gtk_window_is_active(Object window);
extern Window gdk_x11_window_get_xid(Object window);
extern size_t gtk_file_chooser_get_type(void);
extern char *gtk_file_chooser_get_current_folder(Object dialog);
extern char *gtk_file_chooser_get_filename(Object dialog);
extern int gtk_file_chooser_set_filename(Object dialog, const char *path);
extern List *gtk_file_chooser_list_filters(Object dialog);
extern Object gtk_file_chooser_get_filter(Object dialog);
extern void gtk_file_chooser_set_filter(Object dialog, Object filter);
extern const char *gtk_file_filter_get_name(Object filter);
extern void g_slist_free(List *list);
extern void gtk_window_iconify(Object window);
extern void gtk_window_deiconify(Object window);
extern void gtk_window_present(Object window);
extern size_t gtk_message_dialog_get_type(void);
extern Object gtk_dialog_get_widget_for_response(Object dialog, int response);
extern size_t gtk_button_get_type(void);
extern const char *gtk_button_get_label(Object button);
extern void gtk_button_clicked(Object button);
extern size_t gtk_container_get_type(void);
extern void gtk_container_forall(Object container, void (*call)(Object, void *), void *data);

// The name of the script world that the probe and the driver share.
static const char *World = "probe";

// The milliseconds between two looks at the windows.
static const unsigned LookMilliseconds = 4;

// The answer of a file dialog for its button that chooses the file, as GTK numbers it.
static const int AcceptResponse = -3;

// The most looks at the answer of the window manager, 50 microseconds apart.
static const int ManagerLooks = 20000;

// The socket to the driver.
static int Driver = -1;

// The web view with the page of the app.
static Object View;

// The connection to the X server through which the main thread looks.
static Display *Looker;

// The thread of the orders and the main thread both write to the driver.
static pthread_mutex_t Writing = PTHREAD_MUTEX_INITIALIZER;

// A text that grows.
typedef struct Text {
    char *data;
    size_t length, room;
} Text;

// Adds what the format gives to the text.
static void Add(Text *text, const char *format, ...) {
    va_list list, again;
    va_start(list, format);
    va_copy(again, list);
    size_t length = vsnprintf(NULL, 0, format, list);

    if (text->length + length + 1 > text->room) {
        text->room = (text->length + length + 1) * 2;
        text->data = realloc(text->data, text->room);
    }

    vsnprintf(text->data + text->length, length + 1, format, again);
    text->length += length;
    va_end(list);
    va_end(again);
}

// Adds the string in JSON, or null.
static void AddString(Text *text, const char *string) {
    if (!string) {
        Add(text, "null");
        return;
    }

    Add(text, "\"");

    for (const unsigned char *at = (const unsigned char *)string; *at; at++) {
        if (*at == '"' || *at == '\\') Add(text, "\\%c", *at);
        else if (*at < 32) Add(text, "\\u%04x", *at);
        else Add(text, "%c", *at);
    }

    Add(text, "\"");
}

// Adds a truth value of JSON after its name.
static void AddFlag(Text *text, const char *name, int value) {
    Add(text, ",\"%s\":%s", name, value ? "true" : "false");
}

// Sends the line to the driver and gives its memory back.
static void Send(Text *line) {
    const char *rest = line->data;
    size_t length = line->length;
    pthread_mutex_lock(&Writing);

    while (length > 0) {
        ssize_t sent = send(Driver, rest, length, MSG_NOSIGNAL);

        if (sent <= 0) break;

        rest += sent;
        length -= sent;
    }

    pthread_mutex_unlock(&Writing);
    free(line->data);
}

// Answers the order of the number, with an error if there is one.
static void Answer(long number, const char *error) {
    Text line = {0};
    Add(&line, "{\"Id\":%ld,\"%s\":", number, error ? "Error" : "Value");
    AddString(&line, error ? error : "null");
    Add(&line, "}\n");
    Send(&line);
}

// An order for the main thread, with its number.
typedef struct Order {
    long number;
    char *body;
    const char *world;
} Order;

// Hands the order for a script in the world to the main thread, on which alone GTK and WebKitGTK run.
static void RunInWorld(int (*call)(void *), long number, char *body, const char *world) {
    Order *order = malloc(sizeof(Order));
    order->number = number;
    order->body = body;
    order->world = world;
    g_idle_add(call, order);
}

// Hands the order to the main thread.
static void RunOnMain(int (*call)(void *), long number, char *body) { RunInWorld(call, number, body, World); }

// Gives back the memory of the order.
static void EndOrder(Order *order) {
    free(order->body);
    free(order);
}

// Sends the answer of the page to its order.
static void TakePageAnswer(Object view, Object result, void *data) {
    long number = (long)data;
    void *error = NULL;
    Object value = webkit_web_view_call_async_javascript_function_finish(view, result, &error);

    if (!value) {
        // A GError starts with two numbers of 32 bits, before its message.
        Answer(number, error ? *(char **)((char *)error + 8) : "The page gave no answer.");

        if (error) g_error_free(error);

        return;
    }

    char *text = jsc_value_to_string(value);
    Text line = {0};
    Add(&line, "{\"Id\":%ld,\"Value\":", number);
    AddString(&line, text);
    Add(&line, "}\n");
    Send(&line);
    g_free(text);
    g_object_unref(value);
}

// Runs the script of the order in the page.
static int RunScript(void *data) {
    Order *order = data;

    if (!View) {
        Answer(order->number, "The app opened no page.");
        EndOrder(order);
        return 0;
    }

    webkit_web_view_call_async_javascript_function(View, order->body, -1, NULL, order->world, NULL, NULL,
        TakePageAnswer, (void *)order->number);
    EndOrder(order);
    return 0;
}

// The numbers in the property of the window, which the caller gives back with XFree.
static unsigned long *Property(Window window, const char *name, unsigned long *count) {
    Atom type;
    int format;
    unsigned long left;
    unsigned char *value = NULL;
    *count = 0;
    XGetWindowProperty(Looker, window, XInternAtom(Looker, name, False), 0, 64, False, AnyPropertyType, &type, &format,
        count, &left, &value);
    return (unsigned long *)value;
}

// Whether the property of the window holds the state.
static int HasState(Window window, const char *state) {
    unsigned long count;
    unsigned long *values = Property(window, "_NET_WM_STATE", &count);
    int has = 0;

    for (unsigned long index = 0; index < count; index++) has |= values[index] == XInternAtom(Looker, state, False);

    if (values) XFree(values);

    return has;
}

// Whether a program holds the mouse, so that a press goes to that program alone. The X server never gives the mouse to
// a window that does not show, and says so only while no program holds it.
static int IsMouseHeld(void) {
    static Window hidden;

    if (!hidden) hidden = XCreateSimpleWindow(Looker, DefaultRootWindow(Looker), 0, 0, 1, 1, 0, 0, 0);

    return XGrabPointer(Looker, hidden, False, 0, GrabModeAsync, GrabModeAsync, None, None, CurrentTime)
        != GrabNotViewable;
}

// Whether the page fills the window. At the start it lies beside the splash, which would take a click.
static int IsPageInPlace(Object top) {
    int left = -1, up = -1;
    gtk_widget_translate_coordinates(View, top, 0, 0, &left, &up);
    return left == 0 && up == 0 && gtk_widget_get_allocated_width(View) == gtk_widget_get_allocated_width(top)
        && gtk_widget_get_allocated_height(View) == gtk_widget_get_allocated_height(top);
}

// Whether the object is of the type of GTK.
static int Is(Object object, size_t type) { return g_type_check_instance_is_a(object, type); }

// Adds the label of the widget when it is a button that shows, and else walks through what it holds.
static void AddButton(Object widget, void *data) {
    Text *buttons = data;

    if (Is(widget, gtk_button_get_type())) {
        if (!gtk_widget_get_mapped(widget) || !gtk_button_get_label(widget)) return;

        Add(buttons, buttons->length ? "," : "");
        AddString(buttons, gtk_button_get_label(widget));
    } else if (Is(widget, gtk_container_get_type())) {
        gtk_container_forall(widget, AddButton, data);
    }
}

// Adds the names of the types of files that the dialog offers, the chosen one first.
static void AddTypes(Text *text, Object dialog) {
    Object chosen = gtk_file_chooser_get_filter(dialog);
    List *all = gtk_file_chooser_list_filters(dialog);

    if (chosen) AddString(text, gtk_file_filter_get_name(chosen));

    for (List *at = all; at; at = at->next) {
        if (at->data == chosen) continue;

        Add(text, chosen || at != all ? "," : "");
        AddString(text, gtk_file_filter_get_name(at->data));
    }

    g_slist_free(all);
}

// Adds the dialog or the message.
static void DescribeDialog(Text *text, Object dialog) {
    int isChooser = Is(dialog, gtk_file_chooser_get_type());
    char *folder = isChooser ? gtk_file_chooser_get_current_folder(dialog) : NULL;
    char *file = isChooser ? gtk_file_chooser_get_filename(dialog) : NULL;
    Object accept = isChooser ? gtk_dialog_get_widget_for_response(dialog, AcceptResponse) : NULL;
    char *said = NULL;

    Text buttons = {0};

    if (!isChooser) gtk_container_forall(dialog, AddButton, &buttons);

    if (Is(dialog, gtk_message_dialog_get_type())) g_object_get(dialog, "text", &said, NULL);

    Add(text, "{\"Title\":");
    AddString(text, gtk_window_get_title(dialog) ? gtk_window_get_title(dialog) : "");
    Add(text, ",\"Text\":");
    AddString(text, said ? said : "");
    AddFlag(text, "HasKeys", gtk_window_is_active(dialog));
    Add(text, ",\"Buttons\":[%s],\"Types\":[", buttons.data ? buttons.data : "");

    if (isChooser) AddTypes(text, dialog);

    Add(text, "],\"Folder\":");
    AddString(text, folder);
    Add(text, ",\"File\":");
    AddString(text, accept && gtk_widget_is_sensitive(accept) ? file : NULL);
    Add(text, "}");
    free(buttons.data);
    g_free(said);
    g_free(file);
    g_free(folder);
}

// Adds the number of the open lists and menus and each dialog of the app, whose window is given.
static void DescribeOthers(Text *text, Object top) {
    List *all = gtk_window_list_toplevels();
    Text dialogs = {0};
    int popUps = 0;
    Add(&dialogs, "[");

    for (List *at = all; at; at = at->next) {
        if (at->data == top || !gtk_widget_get_mapped(at->data)) continue;

        // GTK numbers the windows without a frame, such as menus, with 1.
        if (gtk_window_get_window_type(at->data) == 1) {
            popUps++;
            continue;
        }

        if (dialogs.length > 1) Add(&dialogs, ",");

        DescribeDialog(&dialogs, at->data);
    }

    g_list_free(all);
    Add(text, ",\"PopUpCount\":%d,\"Dialogs\":%s]", popUps, dialogs.data);
    free(dialogs.data);
}

// Adds the least width and height of the window, which every window manager reads from this property.
static void AddLeastSize(Text *text, Window window) {
    XSizeHints hints = {0};
    long given;

    if (XGetWMNormalHints(Looker, window, &hints, &given) && hints.flags & PMinSize) {
        Add(text, ",\"LeastSize\":[%d,%d]", hints.min_width, hints.min_height);
    }
}

// Adds what the X server and GTK say of the windows of the app now. An app that could not start has only a message.
static void Describe(Text *text) {
    if (!View) {
        Add(text, "{\"Left\":0,\"Top\":0,\"Width\":0,\"Height\":0,\"Title\":\"\",\"IsVisible\":false,"
            "\"IsActive\":false,\"IsMaximized\":false,\"IsMinimized\":false,\"IsMouseHeld\":false,"
            "\"IsPageInPlace\":false,\"IsDragged\":null");
        DescribeOthers(text, NULL);
        Add(text, "}");
        return;
    }

    Object top = gtk_widget_get_toplevel(View);
    Window window = gdk_x11_window_get_xid(gtk_widget_get_window(top)), child, root = DefaultRootWindow(Looker);
    XWindowAttributes size = {0};
    int left = 0, up = 0;
    unsigned long count;
    XGetWindowAttributes(Looker, window, &size);
    XTranslateCoordinates(Looker, window, root, 0, 0, &left, &up, &child);
    unsigned long *active = Property(root, "_NET_ACTIVE_WINDOW", &count);
    int isActive = count > 0 && active[0] == window;

    if (active) XFree(active);

    Add(text, "{\"Left\":%d,\"Top\":%d,\"Width\":%d,\"Height\":%d,\"Title\":", left, up, size.width, size.height);
    AddString(text, gtk_window_get_title(top));
    AddFlag(text, "IsVisible", size.map_state == IsViewable);
    AddFlag(text, "IsActive", isActive);
    AddFlag(text, "IsMaximized", HasState(window, "_NET_WM_STATE_MAXIMIZED_VERT"));
    AddFlag(text, "IsMinimized", HasState(window, "_NET_WM_STATE_HIDDEN"));
    AddFlag(text, "IsMouseHeld", IsMouseHeld());
    AddFlag(text, "IsPageInPlace", IsPageInPlace(top));
    Add(text, ",\"IsDragged\":null");
    AddLeastSize(text, window);
    DescribeOthers(text, top);
    Add(text, "}");
}

// Tells the driver the state of the windows when it differs from the one told last.
static int Look(void *data) {
    static char *told;
    Text line = {0};
    Add(&line, "{\"State\":");
    Describe(&line);
    Add(&line, "}\n");

    if (told && !strcmp(told, line.data)) {
        free(line.data);
        return 1;
    }

    free(told);
    told = strdup(line.data);
    Send(&line);
    return 1;
}

// Answers the order after the state that its effect left.
static int Settle(void *data) {
    Order *order = data;
    XSync(Looker, False);
    Look(NULL);
    Answer(order->number, NULL);
    EndOrder(order);
    return 0;
}

// The open window of the app of the type, or none.
static Object OpenWindow(size_t type) {
    List *all = gtk_window_list_toplevels();
    Object found = NULL;

    for (List *at = all; at && !found; at = at->next) {
        if (Is(at->data, type) && gtk_widget_get_mapped(at->data)) found = at->data;
    }

    g_list_free(all);
    return found;
}

// Selects the file of the order in the open dialog.
static int SelectFile(void *data) {
    Order *order = data;
    Object dialog = OpenWindow(gtk_file_chooser_get_type());

    if (dialog) gtk_file_chooser_set_filename(dialog, order->body);

    Answer(order->number, dialog ? NULL : "No dialog for a file is open.");
    EndOrder(order);
    return 0;
}

// Has the open dialog show the files of the type with the name.
static int ChooseType(void *data) {
    Order *order = data;
    Object dialog = OpenWindow(gtk_file_chooser_get_type());
    List *all = dialog ? gtk_file_chooser_list_filters(dialog) : NULL;
    Object type = NULL;

    for (List *at = all; at; at = at->next) {
        if (!strcmp(gtk_file_filter_get_name(at->data), order->body)) type = at->data;
    }

    g_slist_free(all);

    if (type) gtk_file_chooser_set_filter(dialog, type);

    Answer(order->number, type ? NULL : "No open dialog offers this type of files.");
    EndOrder(order);
    return 0;
}

// Minimizes the window of the app.
static int Minimize(void *data) {
    Order *order = data;
    gtk_window_iconify(gtk_widget_get_toplevel(View));
    Answer(order->number, NULL);
    EndOrder(order);
    return 0;
}

// Brings the minimized window back, as a click in a list of windows does.
static int Restore(void *data) {
    Order *order = data;
    Object top = gtk_widget_get_toplevel(View);
    gtk_window_deiconify(top);
    gtk_window_present(top);
    Answer(order->number, NULL);
    EndOrder(order);
    return 0;
}

// The button with a label, which a walk through the widgets of a window looks for.
typedef struct Search {
    const char *label;
    Object button;
} Search;

// Notes the widget when it is the button, and else walks through what it holds.
static void FindButton(Object widget, void *data) {
    Search *search = data;

    if (Is(widget, gtk_button_get_type())) {
        const char *label = gtk_button_get_label(widget);

        if (label && !strcmp(label, search->label)) search->button = widget;
    } else if (Is(widget, gtk_container_get_type())) {
        gtk_container_forall(widget, FindButton, search);
    }
}

// Clicks the button of the order in the open message. The answer goes first, because the click can end the app.
static int ClickButton(void *data) {
    Order *order = data;
    Object message = OpenWindow(gtk_message_dialog_get_type());
    Search search = {order->body, NULL};

    if (message) FindButton(message, &search);

    Answer(order->number, search.button ? NULL : "No message with this button is open.");

    if (search.button) gtk_button_clicked(search.button);

    EndOrder(order);
    return 0;
}

// Waits for the microseconds.
static void Pause(long microseconds) {
    struct timespec time = {microseconds / 1000000, microseconds % 1000000 * 1000};
    nanosleep(&time, NULL);
}

// Returns once the window manager handled every event before this call. It answers each request for the size of a
// frame, also for a window that never shows. A press that comes while xfwm4 still handles the last one gets lost.
static void MeetManager(Display *display) {
    static Window asking;
    static int isAnswering = 1;
    Atom answer = XInternAtom(display, "_NET_FRAME_EXTENTS", False);
    XEvent event = {0};

    if (!isAnswering) return;

    if (!asking) {
        asking = XCreateSimpleWindow(display, DefaultRootWindow(display), 0, 0, 1, 1, 0, 0, 0);
        XSelectInput(display, asking, PropertyChangeMask);
    }

    event.xclient.type = ClientMessage;
    event.xclient.window = asking;
    event.xclient.message_type = XInternAtom(display, "_NET_REQUEST_FRAME_EXTENTS", False);
    event.xclient.format = 32;
    XSendEvent(display, DefaultRootWindow(display), False, SubstructureNotifyMask | SubstructureRedirectMask,
        &event);
    XFlush(display);

    for (int look = 0; look < ManagerLooks; look++) {
        if (XCheckTypedWindowEvent(display, asking, PropertyNotify, &event) && event.xproperty.atom == answer) return;

        Pause(50);
    }

    isAnswering = 0;
    fprintf(stderr, "probe: the window manager does not answer\n");
}

// The pointer of Mutter's interface for remote desktops: its session, where it is, and how many buttons are down.
typedef struct MutterPointer {
    Object bus;
    char *session;
    int left, top, held;
} MutterPointer;

static const char *MutterName = "org.gnome.Mutter.RemoteDesktop";
static const char *MutterPath = "/org/gnome/Mutter/RemoteDesktop";
static const char *MutterSession = "org.gnome.Mutter.RemoteDesktop.Session";

// A way that is longer than any screen.
static const double Far = -10000;

// Calls the method of the object of Mutter and gives its answer.
static void *CallMutter(MutterPointer *pointer, const char *path, const char *interface, const char *method,
    void *values) {
    void *error = NULL;
    void *answer = g_dbus_connection_call_sync(pointer->bus, MutterName, path, interface, method, values, NULL, 0, 5000,
        NULL, &error);

    if (error) {
        fprintf(stderr, "probe: %s failed: %s\n", method, *(char **)((char *)error + 8));
        g_error_free(error);
    }

    return answer;
}

// Opens the pointer.
static void OpenMutterPointer(MutterPointer *pointer) {
    pointer->bus = g_bus_get_sync(2, NULL, NULL);
    void *answer = CallMutter(pointer, MutterPath, MutterName, "CreateSession", NULL);

    if (answer) g_variant_get(answer, "(o)", &pointer->session);

    CallMutter(pointer, pointer->session, MutterSession, "Start", NULL);
}

// Moves the pointer by the distance, because the interface takes no place.
static void MoveMutterBy(MutterPointer *pointer, double right, double down) {
    CallMutter(pointer, pointer->session, MutterSession, "NotifyPointerMotionRelative",
        g_variant_new("(dd)", right, down));
}

// Moves the pointer through the corner of the screen to the place until the X server has it there. Xwayland knows a new
// pointer only after a moment.
static void MoveMutterFromCorner(MutterPointer *pointer, Display *display, int left, int top) {
    int x = -1, y = -1, other;
    unsigned mask;
    Window window;

    for (int look = 0; look < 1000 && (x != left || y != top); look++) {
        if (look % 25 == 0) {
            MoveMutterBy(pointer, Far, Far);
            MoveMutterBy(pointer, left, top);
        }

        Pause(2000);
        XQueryPointer(display, DefaultRootWindow(display), &window, &window, &x, &y, &other, &other, &mask);
    }
}

// Moves the pointer to the place. A pointer that already stands there goes to the pixel beside it first, because Mutter
// can take the moves to the corner and back as one that ends where it began, and then tells Xwayland nothing.
static void MoveMutter(MutterPointer *pointer, Display *display, int left, int top) {
    int x, y, other;
    unsigned mask;
    Window window;

    if (pointer->held) {
        MoveMutterBy(pointer, left - pointer->left, top - pointer->top);
    } else {
        XQueryPointer(display, DefaultRootWindow(display), &window, &window, &x, &y, &other, &other, &mask);

        if (x == left && y == top) MoveMutterFromCorner(pointer, display, abs(left - 1), top);

        MoveMutterFromCorner(pointer, display, left, top);
    }

    pointer->left = left;
    pointer->top = top;
}

// Presses or releases the button, 1 for the left, 2 for the middle and 3 for the right one. Linux numbers them 0x110,
// 0x112 and 0x111.
static void PressMutter(MutterPointer *pointer, int button, int isDown) {
    static const int codes[] = {0, 0x110, 0x112, 0x111};
    pointer->held += isDown ? 1 : -1;
    CallMutter(pointer, pointer->session, MutterSession, "NotifyPointerButton",
        g_variant_new("(ib)", codes[button], isDown));
}

// Sends the steps of input, one right after the other: m and a place moves the pointer, d and u with a number press and
// release a button, k and K with a keysym press and release a key, and p waits for the microseconds.
static void Input(Display *display, MutterPointer *mutter, char *steps) {
    for (char *step = strtok(steps, " \n"); step; step = strtok(NULL, " \n")) {
        long first = strtol(step + 1, NULL, 10);
        char *comma = strchr(step, ',');
        long second = comma ? strtol(comma + 1, NULL, 10) : 0;
        int isDown = *step == 'd' || *step == 'k';

        if (*step == 'p') {
            XFlush(display);
            Pause(first);
        } else if (*step == 'k' || *step == 'K') {
            XTestFakeKeyEvent(display, XKeysymToKeycode(display, first), isDown, 0);
        } else if (*step == 'm') {
            if (mutter) MoveMutter(mutter, display, first, second);
            else XTestFakeMotionEvent(display, -1, first, second, 0);
        } else {
            if (isDown) MeetManager(display);

            if (mutter) PressMutter(mutter, first, isDown);
            else XTestFakeButtonEvent(display, first, isDown, 0);
        }
    }

    XSync(display, False);
}

// What came from the driver and was not read yet. A FILE of the C library would hold up the end of the app, because
// exit waits for its lock, which the thread holds while it waits for an order.
typedef struct Orders {
    char data[4096];
    size_t start, end;
} Orders;

// Reads as many bytes. Returns 0 when the driver ended.
static int ReadBytes(Orders *orders, char *bytes, size_t length) {
    while (length > 0) {
        if (orders->start == orders->end) {
            ssize_t got = read(Driver, orders->data, sizeof(orders->data));

            if (got <= 0) return 0;

            orders->start = 0;
            orders->end = got;
        }

        size_t waiting = orders->end - orders->start;
        size_t part = waiting < length ? waiting : length;
        memcpy(bytes, orders->data + orders->start, part);
        orders->start += part;
        bytes += part;
        length -= part;
    }

    return 1;
}

// Reads a line without its break into the memory, which grows. Returns 0 when the driver ended.
static int ReadLine(Orders *orders, char **line, size_t *room) {
    size_t length = 0;

    for (;;) {
        if (length + 1 > *room) *line = realloc(*line, *room = *room * 2 + 256);

        if (!ReadBytes(orders, *line + length, 1)) return 0;

        if ((*line)[length] == '\n') break;

        length++;
    }

    (*line)[length] = 0;
    return 1;
}

// Takes the order with the letter and the number. Returns 0 when the driver ended.
static int TakeOrder(Display *display, MutterPointer *mutter, Orders *orders, char letter, long number, char *rest) {
    if (letter == 'E' || letter == 'A') {
        size_t length = strtoul(rest, NULL, 10);
        char *script = calloc(1, length + 1);

        if (!ReadBytes(orders, script, length)) return 0;

        RunInWorld(RunScript, number, script, letter == 'E' ? World : NULL);
    } else if (letter == 'S') {
        MeetManager(display);
        RunOnMain(Settle, number, NULL);
    } else if (letter == 'C') {
        RunOnMain(SelectFile, number, strdup(rest));
    } else if (letter == 'T') {
        RunOnMain(ChooseType, number, strdup(rest));
    } else if (letter == 'B') {
        RunOnMain(ClickButton, number, strdup(rest));
    } else if (letter == 'M' || letter == 'R') {
        RunOnMain(letter == 'M' ? Minimize : Restore, number, NULL);
    } else {
        Input(display, mutter, rest);
        Answer(number, NULL);
    }

    return 1;
}

// Takes the orders of the driver until it ends.
static void *Listen(void *data) {
    static Orders orders;
    static MutterPointer pointer;
    Display *display = XOpenDisplay(NULL);
    const char *kind = getenv("PROBE_POINTER");
    MutterPointer *mutter = kind && !strcmp(kind, "mutter") ? &pointer : NULL;
    char *line = NULL;
    size_t room = 0;
    XTestGrabControl(display, True);

    if (mutter) OpenMutterPointer(mutter);

    while (ReadLine(&orders, &line, &room)) {
        char *rest;
        long number = strtol(line + 2, &rest, 10);

        if (!TakeOrder(display, mutter, &orders, line[0], number, *rest ? rest + 1 : rest)) break;
    }

    return NULL;
}

// Keeps the probe out of the programs that the app starts.
__attribute__((constructor)) static void Load(void) { unsetenv("LD_PRELOAD"); }

// The text of the file.
static char *ReadFile(const char *path) {
    FILE *file = fopen(path, "r");
    fseek(file, 0, SEEK_END);
    long length = ftell(file);
    rewind(file);
    char *text = calloc(1, length + 1);

    if (fread(text, 1, length, file) != (size_t)length) text[0] = 0;

    fclose(file);
    return text;
}

// A window can end between a look at it and the next one, which ends no program.
static int PassError(Display *display, XErrorEvent *event) { return 0; }

// Connects to the driver, once, and looks at the windows from then on. Returns 0 when there is no driver.
static int Connect(void) {
    const char *address = getenv("PROBE_SOCKET");

    if (Driver >= 0 || !address) return Driver >= 0;

    struct sockaddr_un place = {.sun_family = AF_UNIX};
    strncpy(place.sun_path, address, sizeof(place.sun_path) - 1);
    Driver = socket(AF_UNIX, SOCK_STREAM | SOCK_CLOEXEC, 0);

    if (connect(Driver, (struct sockaddr *)&place, sizeof(place))) {
        perror("probe");
        return 0;
    }

    Looker = XOpenDisplay(NULL);
    XSetErrorHandler(PassError);
    pthread_t thread;
    pthread_create(&thread, NULL, Listen, NULL);
    g_timeout_add(LookMilliseconds, Look, NULL);
    return 1;
}

// Adds the script of the driver to the web view when that gets its first address.
static void Attach(Object view) {
    if (View || !getenv("PROBE_SOCKET")) return;

    View = view;

    if (!Connect()) return;

    char *source = ReadFile(getenv("PROBE_SCRIPT"));
    webkit_user_content_manager_add_script(webkit_web_view_get_user_content_manager(view),
        webkit_user_script_new_for_world(source, 1, 0, World, NULL, NULL));
    free(source);
}

// The two functions through which the app gives a web view its address, each before that of WebKitGTK.
void webkit_web_view_load_uri(Object view, const char *address) {
    Attach(view);
    ((void (*)(Object, const char *))dlsym(RTLD_NEXT, "webkit_web_view_load_uri"))(view, address);
}

void webkit_web_view_load_request(Object view, Object request) {
    Attach(view);
    ((void (*)(Object, Object))dlsym(RTLD_NEXT, "webkit_web_view_load_request"))(view, request);
}

// The function through which an app that cannot start shows its message, before it has a web view.
int gtk_dialog_run(Object dialog) {
    Connect();
    return ((int (*)(Object))dlsym(RTLD_NEXT, "gtk_dialog_run"))(dialog);
}